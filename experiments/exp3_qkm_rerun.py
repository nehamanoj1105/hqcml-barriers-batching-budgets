"""Revision v2: re-execute every QKM task of Experiment 3 with STRATIFIED training subsampling
(Issue 2). Writes results/raw/exp3_qkm_v2.jsonl; VQC and classical raw results are unchanged."""
import sys, os, json, time
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(__file__))
import exp3_ml as e3
RAW = os.path.join(os.path.dirname(__file__), '..', 'results', 'raw')

def task(t):
    return e3.run_qkm(*t)

if __name__ == '__main__':
    tasks = [(ds, c, s) for ds in e3.DATASETS for c in e3.QKM_CONDS for s in (range(20) if c == 'base' else range(10))]
    out = os.path.join(RAW, 'exp3_qkm_v2.jsonl')
    t0 = time.time()
    with Pool(2) as pool, open(out, 'w') as f:
        for k, rows in enumerate(pool.imap_unordered(task, tasks)):
            for r in rows:
                f.write(json.dumps(r, default=float) + '\n')
            if k % 50 == 0:
                print(k, len(tasks), f'{time.time() - t0:.0f}s', flush=True)
    print('done', len(tasks), f'{time.time() - t0:.0f}s')
