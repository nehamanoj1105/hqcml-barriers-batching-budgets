"""Experiment 1 (RQ1): analytical model vs. executed counters (Eq. 8) and vs. discrete-event
simulation (Eqs. 9, 11).

E1a  For every grid point the optimiser is EXECUTED (noiseless state-vector circuits, finite
     shots) and the instrumented executor counts circuits and shots; these are compared with
     Eq. (8). COBYLA: a priori Eq. (8) uses maxiter = I (upper bound); a posteriori uses nfev.
E1b  The executed per-barrier trace is fed to the DES (blocking, single worker: Eq. 11's
     regime) with stochastic latency, per-circuit load time t_load (not in Eq. 11) and
     stochastic classical time; 10 DES seeds per point. Eq. (11) uses the mean parameters.
     Eq. (9) is checked against the DES with b = 1 (one circuit per job) on the I = 10, M = 1 subset.
All times here are SIMULATED/MODELLED device times, not host or QPU measurements.
"""
import sys, os, json, time, itertools
from multiprocessing import Pool
import numpy as np, pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
from hqcml.data import make_split
from hqcml.vqc import VQC
from hqcml.kernel import QKernel
from hqcml.circuits import gate_counts, n_params
from hqcml import analytic as an
from hqcml.des import DESConfig, simulate, t_shot_from_gates

ROOT = os.path.join(os.path.dirname(__file__), '..')
DEV = json.load(open(os.path.join(ROOT, 'configs', 'device.json')))
OPT = json.load(open(os.path.join(ROOT, 'configs', 'optimisers.json')))
GRID = dict(I=[10, 25, 50], P=[4, 8, 12, 16], B=[8, 16, 32], M=[1, 2, 4], S=[128, 256, 512, 1024])
T_SUB = [0.010, 0.050, 0.100, 0.500]
P_TO_NL = {4: (2, 1), 8: (4, 1), 12: (6, 1), 16: (4, 2)}
B_JOB = 32            # circuits per job (fixed in E1)
DES_SEEDS = range(10)
T_CL = 0.005          # assumed mean classical time per iteration (s)


def t_shot_mean(n, L, M):
    ts = [t_shot_from_gates(*gate_counts(n, L, m)[:2], DEV) for m in range(M)]
    return float(np.mean(ts)), t_shot_from_gates(*gate_counts(n, L, 0)[:2], DEV)


def run_point(args):
    wf, I, P, B, M, S = args
    n, L = P_TO_NL[P]
    d = make_split('wbcd', n, 0)
    t0 = time.perf_counter()
    m = VQC(n, L, wf, S=S, M=M, seed=0, lr=OPT['ps']['lr'], spsa_a=OPT['spsa']['spsa_a'],
            spsa_c=OPT['spsa']['spsa_c'], cobyla_rhobeg=OPT['cobyla']['cobyla_rhobeg'])
    m.fit(d['Xtr'], d['ytr'], I, B)
    host = time.perf_counter() - t0
    I_exec = m.nfev if wf == 'cobyla' else I
    nc_apriori = an.n_circ(wf, I, P, B, M)
    nc_post = an.n_circ(wf, I_exec, P, B, M)
    ts_des, ts_an = t_shot_mean(n, L, M)
    trace = list(m.ex.trace)
    count_row = dict(workflow=wf, I=I, P=P, n=n, L=L, B=B, M=M, S=S, I_executed=I_exec,
                     circ_counted=m.ex.n_circuits, shots_counted=m.ex.n_shots,
                     circ_eq8_apriori=nc_apriori, circ_eq8_aposteriori=nc_post,
                     shots_eq8_apriori=S * nc_apriori, shots_eq8_aposteriori=S * nc_post,
                     host_seconds_measured=host, host_sim_seconds_measured=m.ex.sim_seconds,
                     t_shot_analytic=ts_an, t_shot_des=ts_des)
    time_rows = []
    Nit = an.n_it(wf, P, B, M)
    for t_sub in T_SUB:
        eq11_pri = an.t_train_batched(I, Nit, S, ts_an, B_JOB, t_sub, T_CL)
        eq11_post = an.t_train_batched(I_exec, Nit, S, ts_an, B_JOB, t_sub, T_CL)
        for ds in DES_SEEDS:
            cfg = DESConfig(t_shot=ts_des, S=S, b=B_JOB, t_lat=t_sub, lat_cv=DEV['latency_cv'], queue_mean=0.0,
                            workers=1, mode='blocking', t_cl=T_CL, cl_cv=DEV['classical_cv'],
                            t_load=DEV['t_load_per_circuit'], seed=1000 * ds + 7)
            r = simulate(trace, cfg)
            time_rows.append(dict(workflow=wf, I=I, P=P, B=B, M=M, S=S, t_sub=t_sub, des_seed=ds, b=B_JOB,
                                  T_eq11_apriori=eq11_pri, T_eq11_aposteriori=eq11_post, T_des=r.total,
                                  des_latency=r.latency, des_exec=r.exec_time, des_classical=r.classical,
                                  des_jobs=r.n_jobs, eq11_jobs=I_exec * int(np.ceil(Nit / B_JOB))))
    eq9_rows = []
    if I == 10 and M == 1:
        for t_sub in T_SUB:
            N_c = nc_post
            eq9 = an.t_train_simple(S * N_c, N_c, ts_an, t_sub)
            for ds in DES_SEEDS[:3]:
                cfg = DESConfig(t_shot=ts_des, S=S, b=1, t_lat=t_sub, lat_cv=DEV['latency_cv'], queue_mean=0.0,
                                workers=1, mode='blocking', t_cl=0.0, t_load=DEV['t_load_per_circuit'],
                                seed=1000 * ds + 9)
                r = simulate(trace, cfg)
                eq9_rows.append(dict(workflow=wf, I=I, P=P, B=B, S=S, t_sub=t_sub, des_seed=ds,
                                     T_eq9=eq9, T_des_b1=r.total))
    return count_row, time_rows, eq9_rows


def run_kernel(args):
    N, N_test, S = args
    n, L = 4, 1
    d = make_split('wbcd', n, 0)
    q = QKernel(n, L, S=S, seed=0)
    t0 = time.perf_counter(); q.fit(d['Xtr'][:N], d['ytr'][:N]); q.accuracy(d['Xte'][:N_test], d['yte'][:N_test])
    host = time.perf_counter() - t0
    ts = t_shot_from_gates(2 * n * L, 2 * L * 4, DEV)  # compute + uncompute: 2nL RY, 2L*4 CNOT (ring n=4)
    count_row = dict(workflow='kernel', N=N, N_test=N_test, S=S, circ_counted=q.n_circuits,
                     circ_eq8_apriori=an.n_circ_kernel(N, N_test), host_seconds_measured=host)
    rows = []
    Nit = N * (N - 1) // 2
    for t_sub in T_SUB:
        eq11 = an.t_train_batched(1, Nit, S, ts, B_JOB, t_sub, T_CL)
        for ds in DES_SEEDS:
            cfg = DESConfig(t_shot=ts, S=S, b=B_JOB, t_lat=t_sub, lat_cv=DEV['latency_cv'], workers=1,
                            mode='blocking', t_cl=T_CL, cl_cv=DEV['classical_cv'], t_load=DEV['t_load_per_circuit'],
                            seed=1000 * ds + 7)
            r = simulate([Nit], cfg)
            rows.append(dict(workflow='kernel', N=N, S=S, t_sub=t_sub, des_seed=ds, T_eq11_apriori=eq11,
                             T_eq11_aposteriori=eq11, T_des=r.total, des_jobs=r.n_jobs, eq11_jobs=int(np.ceil(Nit / B_JOB))))
    return count_row, rows


if __name__ == '__main__':
    pts = [(wf, I, P, B, M, S) for wf in ('ps', 'spsa', 'cobyla') for I in GRID['I'] for P in GRID['P']
           for B in GRID['B'] for M in GRID['M'] for S in GRID['S']]
    t0 = time.time()
    counts, times, eq9 = [], [], []
    with Pool(2) as pool:
        for k, (c, t, e) in enumerate(pool.imap_unordered(run_point, pts, chunksize=4)):
            counts.append(c); times += t; eq9 += e
            if k % 100 == 0:
                print(k, len(pts), f'{time.time() - t0:.0f}s', flush=True)
        kpts = [(N, Nt, S) for N in (20, 40, 80, 160) for Nt in (20,) for S in GRID['S']]
        for c, t in pool.imap_unordered(run_kernel, kpts):
            counts.append(c); times += t
    raw = os.path.join(ROOT, 'results', 'raw')
    pd.DataFrame(counts).to_csv(os.path.join(raw, 'exp1_counts.csv'), index=False)
    pd.DataFrame(times).to_csv(os.path.join(raw, 'exp1_times.csv'), index=False)
    pd.DataFrame(eq9).to_csv(os.path.join(raw, 'exp1_eq9.csv'), index=False)
    print('done', f'{time.time() - t0:.0f}s')
