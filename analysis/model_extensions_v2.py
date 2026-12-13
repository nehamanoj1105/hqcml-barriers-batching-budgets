"""Revision v2 (Part 6): time models DERIVED from the implemented DES and checked against existing
DES outputs (no new DES runs). Two expressions:
 (A) blocking, one worker, per-circuit load time t_load, mean latency t_lat, mean queue q per job:
     E[T] = I [ N_it (S t_shot + t_load) + ceil(N_it/b) (t_lat + q) + t_cl ]           (Eq. 11 + t_load)
     with a reserved session, q is paid once:  ... + ceil(N_it/b) t_lat ... + q
 (B) asynchronous submission to W workers, no queue, equal job sizes, deterministic latency:
     T = sum over barriers [ t_lat + ceil(J/W) tau_b + t_cl ],  J = ceil(N_it/b), tau_b = b (S t_shot + t_load)
     (with stochastic latency the barrier waits for the slowest job, so (B) is a lower bound in expectation).
"""
import os, sys, json, math
import numpy as np, pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'experiments'))  # release layout: exp2_systems lives in experiments/
ROOT = os.path.join(os.path.dirname(__file__), '..')
RAW = os.path.join(ROOT, 'results', 'raw'); PROC = os.path.join(ROOT, 'results', 'processed')
DEV = json.load(open(os.path.join(ROOT, 'configs', 'device.json')))
rows = []
# (A) on the E1 ablation (I=25, b=32, t_cl=0.005, no queue)
ab = pd.read_csv(os.path.join(RAW, 'exp1_ablation.csv'))
ab['T_A'] = ab.T_eq11 + ab.n_circ * np.where(ab.variant.isin(['full', 'no_jitter']), DEV['t_load_per_circuit'], 0.0)
ab['ape_eq11'] = 100 * (ab.T_des - ab.T_eq11).abs() / ab.T_des
ab['ape_A'] = 100 * (ab.T_des - ab.T_A).abs() / ab.T_des
ab['bias_A'] = 100 * (ab.T_des - ab.T_A) / ab.T_des
A = ab.groupby(['variant', 't_sub']).agg(MAPE_eq11=('ape_eq11', 'mean'), MAPE_extended=('ape_A', 'mean'),
                                         max_APE_extended=('ape_A', 'max'), bias_extended=('bias_A', 'mean')).reset_index()
A.to_csv(os.path.join(PROC, 'model_ext_A_blocking.csv'), index=False)
print(A.round(4).to_string())
# (A) also on the full E1 grid (all workflows, executed traces)
t = pd.read_csv(os.path.join(RAW, 'exp1_times.csv')); c = pd.read_csv(os.path.join(RAW, 'exp1_counts.csv'))
cc = c[c.workflow != 'kernel'][['workflow', 'I', 'P', 'B', 'M', 'S', 'circ_counted', 't_shot_analytic', 't_shot_des']]
tt = t[t.workflow != 'kernel'].merge(cc, on=['workflow', 'I', 'P', 'B', 'M', 'S'])
tt['T_A'] = tt.T_eq11_aposteriori + tt.circ_counted * DEV['t_load_per_circuit']
tt['ape_A'] = 100 * (tt.T_des - tt.T_A).abs() / tt.T_des
tt['bias_A'] = 100 * (tt.T_des - tt.T_A) / tt.T_des
A2 = tt.groupby(['workflow', 't_sub']).agg(MAPE_extended=('ape_A', 'mean'), max_APE=('ape_A', 'max'), bias=('bias_A', 'mean')).reset_index()
A2.to_csv(os.path.join(PROC, 'model_ext_A_full_grid.csv'), index=False)
print(A2.round(3).to_string())
# (B) async, queue 0, against E2 parallel rows
import exp2_systems as e2
d = pd.read_csv(os.path.join(RAW, 'exp2_des.csv'))
p = d[(d.strategy == 'parallel') & (d['queue'] == 0) & (~d.key_comparison)].copy()
def model_B(r):
    tr = e2.TR[r.workflow]; ts = e2.tshot(r.workflow); b = int(r.b); W = int(r.workers)
    tot = 0.0
    for nc in tr:
        J = math.ceil(nc / b); full = nc // b; rem = nc - full * b
        tau = b * (512 * ts + DEV['t_load_per_circuit'])
        # FIFO over W workers: jobs of size b then a remainder job (scheduled last)
        rounds = math.ceil(J / W)
        if rem:
            tau_last = rem * (512 * ts + DEV['t_load_per_circuit'])
            # list scheduling of equal-arrival jobs in FIFO order (remainder job last)
            loads = [0.0] * W
            for j in range(J):
                k = int(np.argmin(loads)); loads[k] += tau if j < full else tau_last
            exec_t = max(loads)
        else:
            exec_t = rounds * tau
        tot += r.latency + exec_t + e2.T_CL
    return tot
g = p.groupby(['workflow', 'b', 'latency', 'workers']).agg(T_des=('T_des', 'mean')).reset_index()
g['T_B'] = g.apply(model_B, axis=1)
g['ape_B'] = 100 * (g.T_des - g.T_B).abs() / g.T_des
g['bias_B'] = 100 * (g.T_des - g.T_B) / g.T_des
B = g.groupby(['workflow', 'latency']).agg(MAPE=('ape_B', 'mean'), max_APE=('ape_B', 'max'), mean_bias=('bias_B', 'mean')).reset_index()
B.to_csv(os.path.join(PROC, 'model_ext_B_async.csv'), index=False)
g.to_csv(os.path.join(PROC, 'model_ext_B_async_cells.csv'), index=False)
print(B.round(3).to_string())
