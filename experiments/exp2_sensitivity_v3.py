"""v3 Phase-6 sensitivity of the DES conclusions to the ASSUMED parameters.
(a) Strategy comparison: t_load in {0, 0.1, 0.5, 2.0} ms x mean latency {10, 100, 1000} ms x mean queue
    {0, 0.5} s x 5 strategies x 3 workload traces, b = 16, W = 4, 20 seed indices (paired across strategies).
(b) Worker scaling: W in {1, 2, 4, 8}, async, b = 16, queue 0, same t_load and latency grid, 10 seeds.
Traces and all other parameters are those of Experiment 2. Raw: results/raw/exp2_sensitivity_v3.csv (new)."""
import sys, os, itertools, time
from multiprocessing import Pool
import pandas as pd
sys.path.insert(0, os.path.dirname(__file__)); sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
import exp2_systems as e2
from hqcml.des import DESConfig, simulate
TL = [0.0, 1e-4, 5e-4, 2e-3]; LAT = [0.01, 0.1, 1.0]; Q = [0.0, 0.5]
STRATS = {'individual': (1, 1, 'blocking', False), 'batched': (16, 1, 'blocking', False), 'session': (16, 1, 'blocking', True),
          'parallel': (16, 4, 'async', False), 'parallel_session': (16, 4, 'async', True)}
WFS = ['ps', 'spsa', 'kernel']

def run(t):
    part, wf, st, tl, lat, q, W, s = t
    b, Wd, mode, sess = STRATS[st] if part == 'a' else (16, W, 'async', False)
    cfg = DESConfig(t_shot=e2.tshot(wf), S=512, b=b, t_lat=lat, lat_cv=e2.DEV['latency_cv'], queue_mean=q, workers=Wd,
                    mode=mode, session=sess, t_cl=e2.T_CL, cl_cv=e2.DEV['classical_cv'], t_load=tl, seed=s * 7919 + 17)
    r = simulate(e2.TR[wf], cfg)
    return dict(part=part, workflow=wf, strategy=st, t_load=tl, latency=lat, queue=q, workers=Wd, b=b, seed=s, T_des=r.total,
                latency_total=r.latency, queue_total=r.queue_wait, exec_total=r.exec_time, classical_total=r.classical, n_jobs=r.n_jobs)

if __name__ == '__main__':
    T = [('a', wf, st, tl, lat, q, 4, s) for wf in WFS for st in STRATS for tl in TL for lat in LAT for q in Q for s in range(20)]
    T += [('b', wf, 'parallel', tl, lat, 0.0, W, s) for wf in WFS for tl in TL for lat in LAT for W in (1, 2, 4, 8) for s in range(10)]
    t0 = time.time()
    with Pool(2) as pool:
        rows = pool.map(run, T, chunksize=50)
    pd.DataFrame(rows).to_csv(os.path.join(e2.ROOT, 'results', 'raw', 'exp2_sensitivity_v3.csv'), index=False)
    print('done', len(rows), f'{time.time()-t0:.0f}s')
