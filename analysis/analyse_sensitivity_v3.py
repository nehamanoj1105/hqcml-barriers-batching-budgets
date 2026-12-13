"""v3 analysis of results/raw/exp2_sensitivity_v3.csv: are the Experiment 2 conclusions robust to the
assumed per-circuit load time, latency and queueing delay?"""
import os, sys, math, json
import numpy as np, pandas as pd
from scipy import stats
ROOT = os.path.join(os.path.dirname(__file__), '..'); sys.path.insert(0, os.path.join(ROOT, 'src')); sys.path.insert(0, os.path.join(ROOT, 'experiments')); sys.path.insert(0, os.path.dirname(__file__))
import exp2_systems as e2
from hqcml.metrics import holm
d = pd.read_csv(os.path.join(ROOT, 'results', 'raw', 'exp2_sensitivity_v3.csv'))
PROC = os.path.join(ROOT, 'results', 'processed')
a = d[d.part == 'a']
m = a.groupby(['workflow', 't_load', 'latency', 'queue', 'strategy']).T_des.mean().unstack('strategy').reset_index()
m['C1_batched_lt_individual'] = m.batched < m.individual
m['C2_session_lt_batched'] = np.where(m['queue'] > 0, m.session < m.batched, np.nan)
m['C3_parsess_fastest'] = m[['individual', 'batched', 'session', 'parallel', 'parallel_session']].idxmin(axis=1) == 'parallel_session'
m['C3b_parsess_within_1pct_of_fastest'] = m.parallel_session <= 1.01 * m[['individual', 'batched', 'session', 'parallel', 'parallel_session']].min(axis=1)
m['C4_spsa_async_slower_than_session'] = np.where((m.workflow == 'spsa') & (m['queue'] > 0), m.parallel > m.session, np.nan)
m['speedup_batched'] = m.individual / m.batched
m['speedup_parsess_vs_individual'] = m.individual / m.parallel_session
m.to_csv(os.path.join(PROC, 'sensitivity_strategy_v3.csv'), index=False)
summ = dict(cells=len(m),
            C1=f"{int(m.C1_batched_lt_individual.sum())}/{len(m)}",
            C2=f"{int(np.nansum(m.C2_session_lt_batched))}/{int(m.C2_session_lt_batched.notna().sum())}",
            C3=f"{int(m.C3_parsess_fastest.sum())}/{len(m)}",
            C3b=f"{int(m.C3b_parsess_within_1pct_of_fastest.sum())}/{len(m)}",
            C4=f"{int(np.nansum(m.C4_spsa_async_slower_than_session))}/{int(m.C4_spsa_async_slower_than_session.notna().sum())}",
            speedup_parsess_range=[float(m.speedup_parsess_vs_individual.min()), float(m.speedup_parsess_vs_individual.max())])
not3 = m[~m.C3_parsess_fastest][['workflow', 't_load', 'latency', 'queue']]
summ['C3_exceptions'] = not3.values.tolist()
# paired tests of the key conclusions in every cell (Holm within the family of all cells)
tests = []
for (wf, tl, lat, q), g in a.groupby(['workflow', 't_load', 'latency', 'queue']):
    T = {s: gg.set_index('seed').T_des.sort_index().values for s, gg in g.groupby('strategy')}
    for A_, B_ in [('batched', 'individual'), ('session', 'batched'), ('parallel_session', 'session'), ('parallel_session', 'parallel')]:
        if A_ == 'session' and q == 0:
            continue
        p = stats.wilcoxon(T[A_], T[B_]).pvalue if np.any(T[A_] != T[B_]) else 1.0
        tests.append(dict(workflow=wf, t_load=tl, latency=lat, queue=q, A=A_, B=B_, mean_A=T[A_].mean(), mean_B=T[B_].mean(), p=p))
TT = pd.DataFrame(tests); TT['p_holm'] = holm(TT.p.values)
TT['A_faster_sig'] = (TT.p_holm < 0.05) & (TT.mean_A < TT.mean_B)
TT.to_csv(os.path.join(PROC, 'sensitivity_tests_v3.csv'), index=False)
summ['tests'] = len(TT); summ['A_faster_sig'] = int(TT.A_faster_sig.sum())
summ['nonsig_by_contrast'] = TT[~TT.A_faster_sig].groupby(['A', 'B']).size().to_dict()
summ['nonsig_by_contrast'] = {f'{k[0]} vs {k[1]}': int(v) for k, v in summ['nonsig_by_contrast'].items()}
# (b) worker scaling
b = d[d.part == 'b'].groupby(['workflow', 't_load', 'latency', 'workers']).T_des.mean().unstack('workers')
b['speedup_W8'] = b[1] / b[8]
bw = b.speedup_W8.unstack('workflow').reset_index()
bw['order_kernel_ge_ps_gt_spsa'] = (bw.kernel >= bw.ps * 0.95) & (bw.ps > bw.spsa)
bw.to_csv(os.path.join(PROC, 'sensitivity_workers_v3.csv'), index=False)
summ['worker_order_holds'] = f"{int(bw.order_kernel_ge_ps_gt_spsa.sum())}/{len(bw)}"
summ['spsa_W8_max'] = float(bw.spsa.max()); summ['ps_W8_range'] = [float(bw.ps.min()), float(bw.ps.max())]
summ['kernel_W8_range'] = [float(bw.kernel.min()), float(bw.kernel.max())]
# (c) Eq. (3) error versus assumed load time (blocking b=16, one worker, no queue)
rows = []
bb = a[(a.strategy == 'batched') & (a['queue'] == 0)]
for (wf, tl, lat), g in bb.groupby(['workflow', 't_load', 'latency']):
    tr = e2.TR[wf]; ts = e2.tshot(wf)
    eq3 = sum(nc * 512 * ts + math.ceil(nc / 16) * lat + e2.T_CL for nc in tr)
    eq4 = sum(nc * (512 * ts + tl) + math.ceil(nc / 16) * lat + e2.T_CL for nc in tr)
    rows.append(dict(workflow=wf, t_load=tl, latency=lat, MAPE_eq3=float((100 * (g.T_des - eq3).abs() / g.T_des).mean()),
                     MAPE_eq4=float((100 * (g.T_des - eq4).abs() / g.T_des).mean())))
E = pd.DataFrame(rows); E.to_csv(os.path.join(PROC, 'sensitivity_eq3_vs_tload_v3.csv'), index=False)
summ['eq3_mape_by_tload_lat10ms'] = E[E.latency == 0.01].groupby('t_load').MAPE_eq3.mean().round(2).to_dict()
summ['eq3_mape_by_tload_lat1s'] = E[E.latency == 1.0].groupby('t_load').MAPE_eq3.mean().round(2).to_dict()
summ['eq4_mape_max'] = float(E.MAPE_eq4.max())
summ = {k: (v if not isinstance(v, dict) else {str(kk): vv for kk, vv in v.items()}) for k, v in summ.items()}
json.dump(summ, open(os.path.join(PROC, 'sensitivity_summary_v3.json'), 'w'), indent=1, default=float)
print(json.dumps(summ, indent=1, default=float))
