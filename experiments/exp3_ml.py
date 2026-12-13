"""Experiment 3 (RQ4): noise-aware hybrid ML vs. tuned classical baselines.

Design: one-factor-at-a-time around the baseline condition
    n=4, L=2, S=512, p2=0.001 (two-qubit depolarising after every CNOT), r=0.01 (readout).
Factors: depth L in {1,2,3}; shots S in {128,256,512,1024}; p2 in {0,0.001,0.005,0.01};
readout r in {0,0.01,0.03,0.05}; qubits n in {4,6,8} (READOUT-ONLY noise, p2 = 0, state-vector
backend: noisy density-matrix simulation at n >= 6 exceeded the compute budget).
Models: VQC trained with PS / SPSA / COBYLA (hyper-parameters from configs/optimisers.json),
QKM (fidelity kernel, L_enc=1, N_train capped at 120, SVC C chosen on validation from 4 values).
Classical: LR, RBF-SVM, RF, GB, 4 candidates each chosen on validation, on (a) the same
PCA-n features as the quantum models and (b) the full standardised features.
Seeds: 20 for the baseline condition, 10 otherwise. Same split per seed for every model.
Recorded per run: validation/test accuracy at checkpoints, executed circuits and shots
(counted), HOST-MEASURED wall-clock, and the host time spent in circuit simulation
(which is NOT QPU time).
"""
import sys, os, json, time, itertools, traceback
from multiprocessing import Pool
import numpy as np, pandas as pd
from sklearn.svm import SVC
from sklearn.model_selection import train_test_split
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
from hqcml.data import make_split
from hqcml.vqc import VQC
from hqcml.kernel import QKernel
from hqcml.baselines import run_baseline, GRIDS

ROOT = os.path.join(os.path.dirname(__file__), '..')
OPT = json.load(open(os.path.join(ROOT, 'configs', 'optimisers.json')))
RAW = os.path.join(ROOT, 'results', 'raw')
BASE = dict(n=4, L=2, S=512, p2=0.001, r=0.01)
DATASETS = ['wbcd', 'wine', 'digits']
CK = {'ps': [5, 10, 20, 30, 40, 50], 'spsa': [10, 25, 50, 75, 100], 'cobyla': [10, 25, 50, 75, 100]}
QKM_N = 120
QKM_C = [0.1, 1.0, 10.0, 100.0]


def conditions():
    c = {'base': dict(BASE)}
    for L in (1, 3): c[f'L{L}'] = dict(BASE, L=L)
    for S in (128, 256, 1024): c[f'S{S}'] = dict(BASE, S=S)
    for p in (0.0, 0.005, 0.01): c[f'p2_{p}'] = dict(BASE, p2=p)
    for r in (0.0, 0.03, 0.05): c[f'r_{r}'] = dict(BASE, r=r)
    for n in (4, 6, 8): c[f'q{n}_ro'] = dict(BASE, n=n, p2=0.0)
    return c


COND = conditions()
QKM_CONDS = ['base', 'S128', 'S256', 'S1024', 'p2_0.0', 'p2_0.005', 'p2_0.01', 'r_0.0', 'r_0.03', 'r_0.05',
             'q4_ro', 'q6_ro', 'q8_ro']


def run_vqc(ds, opt, cname, seed):
    c = COND[cname]
    d = make_split(ds, c['n'], seed)
    o = OPT[opt]
    t0 = time.perf_counter()
    m = VQC(c['n'], c['L'], opt, S=c['S'], p2=c['p2'], readout=c['r'], seed=seed, lr=OPT['ps']['lr'],
            spsa_a=OPT['spsa']['spsa_a'], spsa_c=OPT['spsa']['spsa_c'], cobyla_rhobeg=OPT['cobyla']['cobyla_rhobeg'],
            init_scale=OPT['init_scale'])
    m.fit(d['Xtr'], d['ytr'], o['I'], o['B'], checkpoint_at=CK[opt])
    train_wall = time.perf_counter() - t0
    trace = np.cumsum(m.ex.trace)
    rows = []
    for it, th in sorted(m.checkpoints.items()):
        rows.append(dict(dataset=ds, model='vqc_' + opt, condition=cname, seed=seed, checkpoint=it, final=False,
                         val_acc=m.accuracy(d['Xva'], d['yva'], theta=th), test_acc=m.accuracy(d['Xte'], d['yte'], theta=th),
                         circuits=int(trace[it - 1]), shots=int(trace[it - 1]) * c['S']))
    I_done = len(m.ex.trace)
    rows.append(dict(dataset=ds, model='vqc_' + opt, condition=cname, seed=seed, checkpoint=I_done, final=True,
                     val_acc=m.accuracy(d['Xva'], d['yva']), test_acc=m.accuracy(d['Xte'], d['yte']),
                     circuits=m.ex.n_circuits, shots=m.ex.n_shots))
    for r in rows:
        r.update(c); r.update(iterations_executed=I_done, B=o['B'], host_train_seconds_measured=train_wall,
                              host_sim_seconds_measured=m.ex.sim_seconds,
                              host_classical_seconds_measured=float(np.sum(m.classical_seconds)),
                              barrier_trace=json.dumps(list(map(int, m.ex.trace))) if r['final'] else '')
    return rows


def run_qkm(ds, cname, seed):
    c = COND[cname]
    d = make_split(ds, c['n'], seed)
    N = min(QKM_N, len(d['Xtr']))
    # v2: STRATIFIED subsample of the training split (class proportions preserved), seeded.
    # (v1 used rng.permutation(len(Xtr))[:N], i.e. simple random sampling; see methodological_corrections.md)
    if N < len(d['Xtr']):
        idx, _ = train_test_split(np.arange(len(d['Xtr'])), train_size=N, stratify=d['ytr'], random_state=seed)
    else:
        idx = np.arange(len(d['Xtr']))
    Xtr, ytr = d['Xtr'][idx], d['ytr'][idx]
    t0 = time.perf_counter()
    q = QKernel(c['n'], 1, S=c['S'], p2=c['p2'], readout=c['r'], seed=seed)
    G = q.gram_train(Xtr)
    train_circ = q.n_circuits
    c_before_val = q.n_circuits
    Kva = q.gram_cross(d['Xva'], Xtr)
    val_inf_circ = q.n_circuits - c_before_val
    best = None
    for C in QKM_C:
        svc = SVC(kernel='precomputed', C=C).fit(G, ytr)
        va = float(np.mean(svc.predict(Kva) == d['yva']))
        if best is None or va > best[0]:
            best = (va, C, svc)
    train_wall = time.perf_counter() - t0
    c_before_te = q.n_circuits
    Kte = q.gram_cross(d['Xte'], Xtr)
    test_inf_circ = q.n_circuits - c_before_te
    te = float(np.mean(best[2].predict(Kte) == d['yte']))
    row = dict(dataset=ds, model='qkm', condition=cname, seed=seed, checkpoint=1, final=True, val_acc=best[0],
               test_acc=te, circuits=train_circ, shots=train_circ * c['S'], C=best[1], N_train=N,
               iterations_executed=1, host_train_seconds_measured=train_wall, host_sim_seconds_measured=q.sim_seconds,
               val_inference_circuits=val_inf_circ, test_inference_circuits=test_inf_circ,
               n_pos_train_subsample=int((ytr == 1).sum()), n_pos_train_full=int((d['ytr'] == 1).sum()),
               n_train_full=int(len(d['ytr'])), sampling='stratified_v2',
               barrier_trace=json.dumps([int(train_circ)]))
    row.update(c)
    return [row]


def run_classical(ds, seed, n):
    out = []
    d = make_split(ds, n, seed)
    for feat, (Xtr, Xva, Xte) in {'pca': (d['Xtr'], d['Xva'], d['Xte']),
                                  'full': (d['Xtr_full'], d['Xva_full'], d['Xte_full'])}.items():
        if feat == 'full' and n != 4:
            continue
        for name in GRIDS:
            cand, best = run_baseline(name, Xtr, d['ytr'], Xva, d['yva'], Xte, d['yte'], seed)
            for r in cand:
                r.update(dataset=ds, seed=seed, features=feat, n=n, selected=(r['cand'] == best['cand']),
                         host_tuning_seconds_measured=sum(x['fit_seconds_measured'] for x in cand))
                out.append(r)
    return out


def task(t):
    try:
        kind = t[0]
        if kind == 'vqc':
            return ('q', run_vqc(*t[1:]))
        if kind == 'qkm':
            return ('q', run_qkm(*t[1:]))
        return ('c', run_classical(*t[1:]))
    except Exception:
        return ('err', [dict(task=str(t), error=traceback.format_exc())])


def all_tasks():
    T = []
    for ds in DATASETS:
        for seed in range(20):
            T.append(('cls', ds, seed, 4))
        for seed in range(10):
            for n in (6, 8):
                T.append(('cls', ds, seed, n))
        for cname in COND:
            seeds = range(20) if cname == 'base' else range(10)
            for seed in seeds:
                for opt in ('ps', 'spsa', 'cobyla'):
                    T.append(('vqc', ds, opt, cname, seed))
                if cname in QKM_CONDS:
                    T.append(('qkm', ds, cname, seed))
    return T


if __name__ == '__main__':
    tasks = all_tasks()
    if len(sys.argv) > 1 and sys.argv[1] == 'smoke':
        tasks = [('vqc', 'wine', 'ps', 'base', 0), ('vqc', 'wine', 'spsa', 'q8_ro', 0), ('qkm', 'wbcd', 'base', 0),
                 ('cls', 'wine', 0, 4), ('vqc', 'digits', 'cobyla', 'L3', 0)]
        out_q, out_c, out_e = [os.path.join(RAW, f'exp3_smoke_{k}.jsonl') for k in ('quantum', 'classical', 'errors')]
    else:
        out_q, out_c, out_e = [os.path.join(RAW, f'exp3_{k}.jsonl') for k in ('quantum', 'classical', 'errors')]
    done = set()
    if os.path.exists(out_q):
        for line in open(out_q):
            r = json.loads(line)
            if r['final']:
                done.add(('vqc' if r['model'] != 'qkm' else 'qkm', r['dataset'], r['model'].replace('vqc_', ''), r['condition'], r['seed']))
    tasks = [t for t in tasks if not ((t[0] == 'vqc' and ('vqc',) + t[1:] in done) or
                                      (t[0] == 'qkm' and ('qkm', t[1], 'qkm', t[2], t[3]) in done))]
    # longest first for load balance
    tasks.sort(key=lambda t: 0 if t[0] == 'cls' else (1 if t[0] == 'qkm' else 2), reverse=True)
    print('tasks', len(tasks), flush=True)
    t0 = time.time()
    with Pool(2) as pool, open(out_q, 'a') as fq, open(out_c, 'a') as fc, open(out_e, 'a') as fe:
        for k, (kind, rows) in enumerate(pool.imap_unordered(task, tasks)):
            f = {'q': fq, 'c': fc, 'err': fe}[kind]
            for r in rows:
                f.write(json.dumps(r, default=float) + '\n')
            f.flush()
            if k % 25 == 0:
                print(k, len(tasks), f'{time.time() - t0:.0f}s', flush=True)
    print('done', f'{time.time() - t0:.0f}s')
