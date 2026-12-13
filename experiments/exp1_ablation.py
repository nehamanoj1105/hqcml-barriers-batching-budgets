"""Experiment 1 ablation: attribute the DES - Eq.(11) gap to its sources by switching DES
effects off one at a time (per-circuit load time, latency jitter, classical-time jitter).
PS and SPSA only, whose executed traces were verified identical to the Eq.(8) trace in E1a."""
import sys, os, json
import numpy as np, pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
from hqcml import analytic as an
from hqcml.workload import trace_analytic
from hqcml.circuits import gate_counts
from hqcml.des import DESConfig, simulate, t_shot_from_gates
ROOT = os.path.join(os.path.dirname(__file__), '..')
DEV = json.load(open(os.path.join(ROOT, 'configs', 'device.json')))
P_TO_NL = {4: (2, 1), 8: (4, 1), 12: (6, 1), 16: (4, 2)}
rows = []
variants = {'full': dict(t_load=5e-4, lat_cv=0.25, cl_cv=0.1), 'no_load': dict(t_load=0.0, lat_cv=0.25, cl_cv=0.1),
            'no_jitter': dict(t_load=5e-4, lat_cv=0.0, cl_cv=0.0), 'deterministic': dict(t_load=0.0, lat_cv=0.0, cl_cv=0.0)}
for wf in ('ps', 'spsa'):
    for P in (4, 8, 12, 16):
        n, L = P_TO_NL[P]
        ts = t_shot_from_gates(*gate_counts(n, L, 0)[:2], DEV)
        for B in (8, 16, 32):
            I, M, S = 25, 1, 512
            tr = trace_analytic(wf, I, P, B, M); Nit = tr[0]
            for t_sub in (0.01, 0.05, 0.1, 0.5):
                eq11 = an.t_train_batched(I, Nit, S, ts, 32, t_sub, 0.005)
                for vname, v in variants.items():
                    for ds in range(10):
                        r = simulate(tr, DESConfig(t_shot=ts, S=S, b=32, t_lat=t_sub, workers=1, mode='blocking',
                                                   t_cl=0.005, seed=1000 * ds + 3, **v))
                        rows.append(dict(workflow=wf, P=P, B=B, t_sub=t_sub, variant=vname, des_seed=ds,
                                         T_des=r.total, T_eq11=eq11, n_circ=I * Nit))
df = pd.DataFrame(rows)
df.to_csv(os.path.join(ROOT, 'results', 'raw', 'exp1_ablation.csv'), index=False)
df['ape'] = 100 * (df.T_des - df.T_eq11).abs() / df.T_des
df['bias'] = 100 * (df.T_des - df.T_eq11) / df.T_des
out = df.groupby(['variant', 't_sub']).agg(MAPE_pct=('ape', 'mean'), bias_pct=('bias', 'mean'), max_APE_pct=('ape', 'max')).reset_index()
out.to_csv(os.path.join(ROOT, 'results', 'processed', 'exp1_ablation_summary.csv'), index=False)
print(out.to_string())
