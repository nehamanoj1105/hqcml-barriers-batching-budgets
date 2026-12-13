"""Processed tables for Experiment 1 (all numbers computed from results/raw/exp1_*.csv)."""
import os, sys
import numpy as np, pandas as pd
ROOT = os.path.join(os.path.dirname(__file__), '..')
raw = lambda f: pd.read_csv(os.path.join(ROOT, 'results', 'raw', f))
proc = os.path.join(ROOT, 'results', 'processed')
os.makedirs(proc, exist_ok=True)

c = raw('exp1_counts.csv')
c['abs_err_apriori'] = c.circ_counted - c.circ_eq8_apriori
c['abs_err_post'] = c.circ_counted - c.circ_eq8_aposteriori
c['shot_err_post'] = c.shots_counted - c.shots_eq8_aposteriori
summ = c.groupby('workflow').agg(points=('circ_counted', 'size'),
                                 exact_apriori=('abs_err_apriori', lambda s: int((s == 0).sum())),
                                 exact_post=('abs_err_post', lambda s: int((s.fillna(0) == 0).sum())),
                                 max_abs_err_apriori=('abs_err_apriori', lambda s: int(s.abs().max())),
                                 max_rel_err_apriori=('abs_err_apriori', 'size'))
c['rel_err_apriori'] = (c.circ_counted - c.circ_eq8_apriori) / c.circ_eq8_apriori
summ['max_rel_err_apriori'] = c.groupby('workflow').rel_err_apriori.apply(lambda s: s.abs().max())
summ['mape_apriori_pct'] = c.groupby('workflow').rel_err_apriori.apply(lambda s: 100 * s.abs().mean())
summ.to_csv(os.path.join(proc, 'exp1_count_summary.csv'))
print(summ)
cob = c[c.workflow == 'cobyla']
cob_tab = cob.groupby(['I', 'P']).agg(nfev_min=('I_executed', 'min'), nfev_max=('I_executed', 'max'),
                                      rel_err_mean=('rel_err_apriori', 'mean')).reset_index()
cob_tab.to_csv(os.path.join(proc, 'exp1_cobyla_nfev.csv'), index=False)
print(cob_tab)

t = raw('exp1_times.csv')
for k in ('apriori', 'aposteriori'):
    t[f'abs_err_{k}'] = t.T_des - t[f'T_eq11_{k}']
    t[f'rel_err_{k}'] = t[f'abs_err_{k}'] / t.T_des
g = t.groupby(['workflow', 't_sub']).agg(
    n=('T_des', 'size'),
    mean_T_des=('T_des', 'mean'),
    mean_abs_err_post=('abs_err_aposteriori', 'mean'),
    mean_rel_err_post=('rel_err_aposteriori', 'mean'),
    MAPE_post_pct=('rel_err_aposteriori', lambda s: 100 * s.abs().mean()),
    max_APE_post_pct=('rel_err_aposteriori', lambda s: 100 * s.abs().max()),
    MAPE_apriori_pct=('rel_err_apriori', lambda s: 100 * s.abs().mean()),
).reset_index()
g.to_csv(os.path.join(proc, 'exp1_time_error_by_workflow_tsub.csv'), index=False)
print(g.to_string())
ov = t.groupby('workflow').agg(MAPE_post_pct=('rel_err_aposteriori', lambda s: 100 * s.abs().mean()),
                               MAPE_apriori_pct=('rel_err_apriori', lambda s: 100 * s.abs().mean()),
                               bias_post_pct=('rel_err_aposteriori', lambda s: 100 * s.mean()))
ov.to_csv(os.path.join(proc, 'exp1_time_error_overall.csv'))
print(ov)
# load-time attribution: expected unmodelled time = circuits * t_load
cc = c[c.workflow != 'kernel'][['workflow', 'I', 'P', 'B', 'M', 'S', 'circ_counted']]
tt = t[t.workflow != 'kernel'].merge(cc, on=['workflow', 'I', 'P', 'B', 'M', 'S'])
tt['load_share_of_error'] = (tt.circ_counted * 5e-4) / tt.abs_err_aposteriori
print('median share of DES-Eq11 gap explained by per-circuit load time:', tt.load_share_of_error.median())
e9 = raw('exp1_eq9.csv')
e9['rel_err'] = (e9.T_des_b1 - e9.T_eq9) / e9.T_des_b1
g9 = e9.groupby(['workflow', 't_sub']).agg(MAPE_pct=('rel_err', lambda s: 100 * s.abs().mean()),
                                          bias_pct=('rel_err', lambda s: 100 * s.mean())).reset_index()
g9.to_csv(os.path.join(proc, 'exp1_eq9_error.csv'), index=False)
print(g9)
