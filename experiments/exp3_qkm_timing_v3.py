"""v3: re-execute all QKM tasks with SEPARATE host timing of (a) training Gram matrix, (b) validation
Gram + C selection, (c) test Gram, and separate shot counts per category. v2 recorded one host time that
included (a)+(b). Accuracies must reproduce v2 exactly (same seeds); this doubles as a full QKM reproduction.
Raw output: results/raw/exp3_qkm_timing_v3.jsonl (new file)."""
import sys, os, json, time
from multiprocessing import Pool
import numpy as np
from sklearn.svm import SVC
from sklearn.model_selection import train_test_split
sys.path.insert(0, os.path.dirname(__file__)); sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
import exp3_ml as e3
from hqcml.data import make_split
from hqcml.kernel import QKernel

def task(t):
    ds, cname, seed = t
    c = e3.COND[cname]; d = make_split(ds, c['n'], seed)
    N = min(e3.QKM_N, len(d['Xtr']))
    idx = train_test_split(np.arange(len(d['Xtr'])), train_size=N, stratify=d['ytr'], random_state=seed)[0] if N < len(d['Xtr']) else np.arange(len(d['Xtr']))
    Xtr, ytr = d['Xtr'][idx], d['ytr'][idx]
    q = QKernel(c['n'], 1, S=c['S'], p2=c['p2'], readout=c['r'], seed=seed)
    t0 = time.perf_counter(); G = q.gram_train(Xtr); t_train = time.perf_counter() - t0; n_tr = q.n_circuits
    t0 = time.perf_counter(); Kva = q.gram_cross(d['Xva'], Xtr); n_va = q.n_circuits - n_tr
    best = None
    for C in e3.QKM_C:
        svc = SVC(kernel='precomputed', C=C).fit(G, ytr); va = float(np.mean(svc.predict(Kva) == d['yva']))
        if best is None or va > best[0]: best = (va, C, svc)
    t_val = time.perf_counter() - t0
    t0 = time.perf_counter(); Kte = q.gram_cross(d['Xte'], Xtr); n_te = q.n_circuits - n_tr - n_va
    te = float(np.mean(best[2].predict(Kte) == d['yte'])); t_test = time.perf_counter() - t0
    return dict(dataset=ds, model='qkm', condition=cname, seed=seed, val_acc=best[0], test_acc=te, C=best[1], N_train=N,
                train_circuits=n_tr, val_circuits=n_va, test_circuits=n_te, S=c['S'],
                train_shots=n_tr * c['S'], val_shots=n_va * c['S'], test_shots=n_te * c['S'],
                host_train_gram_s=t_train, host_val_gram_and_selection_s=t_val, host_test_gram_s=t_test)

if __name__ == '__main__':
    tasks = [(ds, cn, s) for ds in e3.DATASETS for cn in e3.QKM_CONDS for s in (range(20) if cn == 'base' else range(10))]
    out = os.path.join(e3.RAW, 'exp3_qkm_timing_v3.jsonl'); t0 = time.time()
    with Pool(2) as pool, open(out, 'w') as f:
        for k, r in enumerate(pool.imap_unordered(task, tasks)):
            f.write(json.dumps(r, default=float) + '\n'); f.flush()
            if k % 60 == 0: print(k, len(tasks), f'{time.time()-t0:.0f}s', flush=True)
    print('done', f'{time.time()-t0:.0f}s')
