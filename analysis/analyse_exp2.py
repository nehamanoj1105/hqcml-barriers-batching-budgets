"""Processed tables for Experiment 2 from results/raw/exp2_des.csv."""
import os, sys, itertools
import numpy as np, pandas as pd
from scipy import stats
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
from hqcml.metrics import mean_ci, holm
ROOT = os.path.join(os.path.dirname(__file__), '..')
proc = os.path.join(ROOT, 'results', 'processed')
df = pd.read_csv(os.path.join(ROOT, 'results', 'raw', 'exp2_des.csv'))
main = df[~df.key_comparison]

# 1. batching: blocking batched (and individual) mean time vs b and latency, queue = 0
bt = main[(main.strategy.isin(['individual', 'batched'])) & (main['queue'] == 0)]
tab = bt.groupby(['workflow', 'latency', 'b']).T_des.mean().unstack('b')
ind = tab[1]
speed = tab.div(ind, axis=0) ** -1
speed.to_csv(os.path.join(proc, 'exp2_batching_speedup_q0.csv'))
tab.to_csv(os.path.join(proc, 'exp2_batching_time_q0.csv'))
print('Speed-up of blocking batched over individual (queue 0):\n', speed.round(2).to_string())

# 2. workers in parallel mode: speed-up over W=1 parallel, b=16, queue 0
pw = main[(main.strategy == 'parallel') & (main['queue'] == 0)]
tw = pw.groupby(['workflow', 'b', 'latency', 'workers']).T_des.mean().unstack('workers')
sw = (tw.div(tw[1], axis=0) ** -1)
sw.to_csv(os.path.join(proc, 'exp2_worker_speedup_q0.csv'))
print('\nWorker speed-up (async, queue 0), b=16:\n', sw.xs(16, level='b').round(2).to_string())
print('\nWorker speed-up (async, queue 0), b=1:\n', sw.xs(1, level='b').round(2).to_string())

# 3. session benefit vs queue: session/batched time ratio, b=16
sb = main[(main.strategy.isin(['batched', 'session'])) & (main.b == 16)]
ts = sb.groupby(['workflow', 'latency', 'queue', 'strategy']).T_des.mean().unstack('strategy')
ts['session_speedup'] = ts.batched / ts.session
ts.to_csv(os.path.join(proc, 'exp2_session_effect_b16.csv'))
print('\nSession speed-up (b=16), latency 100 ms:\n', ts.xs(0.1, level='latency').session_speedup.unstack('queue').round(2).to_string())

# 4. share of time that is latency + queue (overhead-bound fraction), individual vs batched b=16
main = main.assign(overhead_share=(main.latency_total + main.queue_total) / main.T_des,
                   exec_share=main.exec_total / main.T_des)
sh = main[(main.strategy.isin(['individual', 'batched'])) & (main.b.isin([1, 16])) & (main['queue'] == 0)]
shares = sh.groupby(['workflow', 'strategy', 'latency']).agg(overhead_share=('overhead_share', 'mean'),
                                                            exec_share=('exec_share', 'mean')).reset_index()
shares.to_csv(os.path.join(proc, 'exp2_overhead_share.csv'), index=False)
print('\nOverhead share:\n', shares.round(3).to_string())

# 5. key comparison, 20 seeds: b=16, latency 100 ms, queue 500 ms, W=4 for parallel
k = df[df.key_comparison]
rows, pv = [], []
for wf in k.workflow.unique():
    g = {s: k[(k.workflow == wf) & (k.strategy == s)].sort_values('seed').T_des.values for s in k.strategy.unique()}
    for s, v in g.items():
        m, sd, lo, hi = mean_ci(v)
        rows.append(dict(workflow=wf, strategy=s, n=len(v), mean=m, sd=sd, ci_lo=lo, ci_hi=hi))
    for a, b in [('batched', 'individual'), ('session', 'batched'), ('parallel', 'session'), ('parallel', 'batched')]:
        u = stats.mannwhitneyu(g[a], g[b], alternative='two-sided')
        r_rb = 1 - 2 * u.statistic / (len(g[a]) * len(g[b]))   # >0: a tends to be smaller (faster) than b
        pooled = np.sqrt((g[a].var(ddof=1) + g[b].var(ddof=1)) / 2)
        pv.append(dict(workflow=wf, A=a, B=b, mean_A=g[a].mean(), mean_B=g[b].mean(), ratio_B_over_A=g[b].mean() / g[a].mean(),
                       p_mwu=u.pvalue, rank_biserial_A_faster=r_rb,
                       cohen_d=(g[b].mean() - g[a].mean()) / pooled if pooled > 0 else np.nan))
kt = pd.DataFrame(rows); kp = pd.DataFrame(pv)
kp['p_holm'] = holm(kp.p_mwu.values)
kt.to_csv(os.path.join(proc, 'exp2_key_comparison_summary.csv'), index=False)
kp.to_csv(os.path.join(proc, 'exp2_key_comparison_tests.csv'), index=False)
print('\nKey comparison (20 seeds):\n', kt.round(3).to_string(), '\n', kp.round(4).to_string())
