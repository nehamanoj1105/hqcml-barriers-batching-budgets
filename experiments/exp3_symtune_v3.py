"""v3 (reviewer objection R1.1): SYMMETRIC tuning. Each VQC optimiser receives 4 hyper-parameter
candidates, selected per seed and dataset on validation accuracy -- the same protocol and candidate
count as each classical baseline. Baseline condition (n=4, L=2, S=512, p2=0.001, r=0.01), 20 seeds.
The pilot-selected value is one of the 4 candidates, so its runs reproduce the v2 runs (check).
Raw output: results/raw/exp3_symtune_v3.jsonl (new file; nothing else is modified)."""
import sys, os, json, time
from multiprocessing import Pool
import numpy as np
sys.path.insert(0, os.path.dirname(__file__)); sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
import exp3_ml as e3
from hqcml.data import make_split
from hqcml.vqc import VQC
OPT = e3.OPT
CANDS = {'ps': [dict(lr=x) for x in (0.03, 0.1, 0.3, 0.6)],
         'spsa': [dict(spsa_a=a, spsa_c=c) for a, c in ((0.6, 0.1), (1.5, 0.1), (3.0, 0.1), (1.5, 0.3))],
         'cobyla': [dict(cobyla_rhobeg=r) for r in (0.1, 0.3, 0.6, 1.0)]}

def task(t):
    ds, opt, ci, seed = t
    c = e3.COND['base']; d = make_split(ds, c['n'], seed); o = OPT[opt]
    hp = dict(lr=OPT['ps']['lr'], spsa_a=OPT['spsa']['spsa_a'], spsa_c=OPT['spsa']['spsa_c'],
              cobyla_rhobeg=OPT['cobyla']['cobyla_rhobeg']); hp.update(CANDS[opt][ci])
    t0 = time.perf_counter()
    m = VQC(c['n'], c['L'], opt, S=c['S'], p2=c['p2'], readout=c['r'], seed=seed, init_scale=OPT['init_scale'], **hp)
    m.fit(d['Xtr'], d['ytr'], o['I'], o['B'], checkpoint_at=e3.CK[opt])
    wall = time.perf_counter() - t0
    return dict(dataset=ds, model='vqc_' + opt, candidate=ci, hp=json.dumps(CANDS[opt][ci]), seed=seed,
                val_acc=m.accuracy(d['Xva'], d['yva']), test_acc=m.accuracy(d['Xte'], d['yte']),
                circuits=m.ex.n_circuits, shots=m.ex.n_shots, host_train_seconds_measured=wall)

if __name__ == '__main__':
    tasks = [(ds, opt, ci, s) for opt in ('ps', 'spsa', 'cobyla') for ds in e3.DATASETS for ci in range(4) for s in range(20)]
    out = os.path.join(e3.RAW, 'exp3_symtune_v3.jsonl'); t0 = time.time()
    with Pool(2) as pool, open(out, 'w') as f:
        for k, r in enumerate(pool.imap_unordered(task, tasks)):
            f.write(json.dumps(r, default=float) + '\n'); f.flush()
            if k % 60 == 0: print(k, len(tasks), f'{time.time()-t0:.0f}s', flush=True)
    print('done', f'{time.time()-t0:.0f}s')
