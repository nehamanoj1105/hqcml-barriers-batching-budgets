"""Revision v2 (reviewer-driven addition): the key E2 comparison lacked a strategy that combines
asynchronous submission to W workers WITH a reserved session. This runs it at the key setting
(b=16, latency 100 ms, queue 500 ms, W=4) with the same 20 seed indices as the other strategies."""
import sys, os, json
import pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
sys.path.insert(0, os.path.dirname(__file__))
import exp2_systems as e2
from hqcml.des import DESConfig, simulate
rows = []
for wf in e2.TR:
    for s in e2.KEY_SEEDS:
        cfg = DESConfig(t_shot=e2.tshot(wf), S=512, b=16, t_lat=0.1, lat_cv=e2.DEV['latency_cv'], queue_mean=0.5,
                        workers=4, mode='async', session=True, t_cl=e2.T_CL, cl_cv=e2.DEV['classical_cv'],
                        t_load=e2.DEV['t_load_per_circuit'], seed=s * 7919 + 17)
        r = simulate(e2.TR[wf], cfg)
        rows.append(dict(workflow=wf, strategy='parallel_session', b=16, latency=0.1, workers=4, queue=0.5, seed=s,
                         T_des=r.total, latency_total=r.latency, queue_total=r.queue_wait, exec_total=r.exec_time,
                         classical_total=r.classical, n_jobs=r.n_jobs, n_circuits=r.n_circuits,
                         n_barriers=len(e2.TR[wf]), key_comparison=True))
pd.DataFrame(rows).to_csv(os.path.join(e2.ROOT, 'results', 'raw', 'exp2_des_parallel_session_v2.csv'), index=False)
print(pd.DataFrame(rows).groupby('workflow').T_des.mean())
