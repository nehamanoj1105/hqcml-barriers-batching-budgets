"""Revision v2 (Issue 1): the key E2 strategy comparison is re-analysed as PAIRED data.
All strategies at a given seed index use the same DES seed (seed*7919+17); observations are therefore
paired by seed index. Tests: Wilcoxon signed-rank (primary), paired t on log time (sensitivity);
effect sizes: matched-pairs rank-biserial r and Cohen's d_z of the log-time difference; Holm over all tests.
The v1 Mann-Whitney analysis is retained in processed/exp2_key_comparison_tests.csv for the record."""
import os, sys
import numpy as np, pandas as pd
from scipy import stats
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
from hqcml.metrics import mean_ci, holm, paired_test
ROOT = os.path.join(os.path.dirname(__file__), '..')
raw = os.path.join(ROOT, 'results', 'raw'); proc = os.path.join(ROOT, 'results', 'processed')
d = pd.read_csv(os.path.join(raw, 'exp2_des.csv'))
k = pd.concat([d[d.key_comparison], pd.read_csv(os.path.join(raw, 'exp2_des_parallel_session_v2.csv'))])
summ, tests = [], []
for wf, g in k.groupby('workflow'):
    T = {s: gg.sort_values('seed').set_index('seed').T_des for s, gg in g.groupby('strategy')}
    for s, v in T.items():
        m, sd, lo, hi = mean_ci(v.values)
        summ.append(dict(workflow=wf, strategy=s, n=len(v), mean_s=m, sd_s=sd, ci_lo=lo, ci_hi=hi))
    for a, b in [('batched', 'individual'), ('session', 'batched'), ('parallel', 'batched'), ('parallel', 'session'),
                 ('parallel_session', 'session'), ('parallel_session', 'parallel')]:
        assert (T[a].index == T[b].index).all()
        x, y = T[a].values, T[b].values
        w = stats.wilcoxon(x, y)
        lt = stats.ttest_rel(np.log(x), np.log(y))
        dl = np.log(y) - np.log(x)
        pt = paired_test(x, y)
        ratio = y / x
        tests.append(dict(workflow=wf, A=a, B=b, n_pairs=len(x), mean_A=x.mean(), mean_B=y.mean(),
                          median_speedup_B_over_A=np.median(ratio), min_ratio=ratio.min(), max_ratio=ratio.max(),
                          wilcoxon_p=w.pvalue, paired_t_log_p=lt.pvalue, rank_biserial_A_vs_B=pt['r_rb'],
                          dz_log=dl.mean() / dl.std(ddof=1) if dl.std(ddof=1) > 0 else np.inf,
                          A_faster_in_all_pairs=bool((x < y).all()), B_faster_in_all_pairs=bool((y < x).all())))
S = pd.DataFrame(summ); Tt = pd.DataFrame(tests)
Tt['wilcoxon_p_holm'] = holm(Tt.wilcoxon_p.values); Tt['paired_t_log_p_holm'] = holm(Tt.paired_t_log_p.values)
S.to_csv(os.path.join(proc, 'exp2_key_comparison_summary_v2.csv'), index=False)
Tt.to_csv(os.path.join(proc, 'exp2_key_comparison_tests_paired_v2.csv'), index=False)
print(S.round(3).to_string()); print(Tt.round(6).to_string())
