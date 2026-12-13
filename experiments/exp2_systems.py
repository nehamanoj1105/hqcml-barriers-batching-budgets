"""Experiment 2 (RQ2, RQ3): batching, latency, workers, queueing, sessions; workflow comparison.

Workloads are the per-barrier traces of EXECUTED training runs (WBCD, n=4, L=2, S=512,
p2=0.001, r=0.01, seed 0; QKM with N=120 training points). Execution is then modelled
with the DES. Strategies:
  individual  : b=1, blocking, no session
  batched     : b>1, blocking, no session
  session     : batched + reserved session (queueing delay paid once per run)
  parallel    : async submission of all jobs of a barrier to W workers (barriers respected)
All times are SIMULATED (DES) times under ASSUMED device parameters (configs/device.json).
"""
import sys, os, json, time, itertools
from multiprocessing import Pool
import numpy as np, pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
from hqcml.data import make_split
from hqcml.vqc import VQC
from hqcml.kernel import QKernel
from hqcml.circuits import gate_counts
from hqcml.des import DESConfig, simulate, t_shot_from_gates

ROOT = os.path.join(os.path.dirname(__file__), '..')
DEV = json.load(open(os.path.join(ROOT, 'configs', 'device.json')))
OPT = json.load(open(os.path.join(ROOT, 'configs', 'optimisers.json')))
BATCH = [1, 4, 8, 16, 32, 64]
LAT = [0.010, 0.050, 0.100, 0.500, 1.000]
WORKERS = [1, 2, 4, 8]
QUEUE = [0.0, 0.100, 0.500, 1.000]
SEEDS = range(10)
KEY_SEEDS = range(20)
T_CL = 0.005


def make_traces():
    path = os.path.join(ROOT, 'results', 'raw', 'exp2_traces.json')
    if os.path.exists(path):
        return json.load(open(path))
    d = make_split('wbcd', 4, 0)
    tr = {}
    for wf in ('ps', 'spsa', 'cobyla'):
        o = OPT[wf]
        m = VQC(4, 2, wf, S=512, p2=0.001, readout=0.01, seed=0, lr=OPT['ps']['lr'], spsa_a=OPT['spsa']['spsa_a'],
                spsa_c=OPT['spsa']['spsa_c'], cobyla_rhobeg=OPT['cobyla']['cobyla_rhobeg'])
        m.fit(d['Xtr'], d['ytr'], o['I'], o['B'])
        tr[wf] = list(map(int, m.ex.trace))
    q = QKernel(4, 1, S=512, p2=0.001, readout=0.01, seed=0)
    q.fit(d['Xtr'][:120], d['ytr'][:120])
    tr['kernel'] = [int(q.n_train_circuits)]
    json.dump(tr, open(path, 'w'))
    return tr


def tshot(wf):
    if wf == 'kernel':
        return t_shot_from_gates(8, 8, DEV)
    return t_shot_from_gates(*gate_counts(4, 2, 0)[:2], DEV)


def run(args):
    wf, strategy, b, lat, W, q, seed = args
    mode = 'async' if strategy == 'parallel' else 'blocking'
    cfg = DESConfig(t_shot=tshot(wf), S=512, b=b, t_lat=lat, lat_cv=DEV['latency_cv'], queue_mean=q,
                    workers=W, mode=mode, session=(strategy == 'session'), t_cl=T_CL, cl_cv=DEV['classical_cv'],
                    t_load=DEV['t_load_per_circuit'], seed=seed * 7919 + 17)
    r = simulate(TR[wf], cfg)
    return dict(workflow=wf, strategy=strategy, b=b, latency=lat, workers=W, queue=q, seed=seed,
                T_des=r.total, latency_total=r.latency, queue_total=r.queue_wait, exec_total=r.exec_time,
                classical_total=r.classical, n_jobs=r.n_jobs, n_circuits=r.n_circuits, n_barriers=len(TR[wf]))


TR = make_traces()

if __name__ == '__main__':
    pts = []
    for wf in TR:
        for lat, q, s in itertools.product(LAT, QUEUE, SEEDS):
            pts.append((wf, 'individual', 1, lat, 1, q, s))
            for b in BATCH[1:]:
                pts.append((wf, 'batched', b, lat, 1, q, s))
                pts.append((wf, 'session', b, lat, 1, q, s))
            for b, W in itertools.product(BATCH, WORKERS):
                pts.append((wf, 'parallel', b, lat, W, q, s))
    # key comparison with 20 seeds: b=16, latency 100 ms, queue 500 ms, W=4
    for wf, s in itertools.product(TR, KEY_SEEDS):
        for strat, b, W in [('individual', 1, 1), ('batched', 16, 1), ('session', 16, 1), ('parallel', 16, 4)]:
            pts.append((wf, 'KEY_' + strat, b, 0.1, W, 0.5, s))
    pts = [(wf, st.replace('KEY_', ''), b, l, W, q, s) + ((st.startswith('KEY_')),) for wf, st, b, l, W, q, s in
           [(p[0], p[1], p[2], p[3], p[4], p[5], p[6]) for p in pts]]
    t0 = time.time()

    def unpack(p):
        return p[:7]
    rows = []
    with Pool(2) as pool:
        res = pool.imap(run, [unpack(p) for p in pts], chunksize=64)
        for k, (p, r) in enumerate(zip(pts, res)):
            r['key_comparison'] = p[7]
            rows.append(r)
            if k % 10000 == 0:
                print(k, len(pts), f'{time.time() - t0:.0f}s', flush=True)
    pd.DataFrame(rows).to_csv(os.path.join(ROOT, 'results', 'raw', 'exp2_des.csv'), index=False)
    print('done', len(rows), f'{time.time() - t0:.0f}s')
