"""Phase-5 audit extension: independent recomputation of further in-text numbers (after the v4 revision).
Output: a05_macro_crosscheck.csv (same format as a03/a04)."""
from pathlib import Path
REPO = Path(__file__).resolve().parents[2]   # repository root (portable)
import os as _os
AUDIT_OUT = Path(_os.environ.get('HQCML_AUDIT_OUT', REPO / 'audit' / 'outputs'))  # override to avoid overwriting supplied outputs
AUDIT_OUT.mkdir(parents=True, exist_ok=True)

import re, json, numpy as np, pandas as pd
from scipy import stats
P = str(REPO); RAW, PROC = P + '/results/raw', P + '/results/processed'
MAN = str(REPO / 'manuscript'); OUT = str(AUDIT_OUT)
M = dict(re.findall(r'\\newcommand\{\\(N[A-Za-z]+)\}\{([^}]*)\}', open(MAN + '/results_macros.tex').read()))
A2 = json.load(open(OUT + '/a02_results.json'))
rows = []


def holm(p):
    p = np.asarray(p, float); m = len(p); o = np.argsort(p); out = np.empty(m); run = 0
    for i, k in enumerate(o):
        run = max(run, (m - i) * p[k]); out[k] = min(1, run)
    return out


def chk(name, fn, ev, tol=None):
    rep = M.get('N' + name)
    try:
        val = fn()
        if isinstance(val, str):
            ok = val.strip() == str(rep).strip()
        else:
            r = float(str(rep).replace(',', '').replace('+', ''))
            dec = len(str(rep).split('.')[1]) if '.' in str(rep) else 0
            ok = abs(r - float(val)) <= (tol if tol is not None else 0.5 * 10 ** (-dec) + 1e-9)
            val = round(float(val), 6)
    except Exception as e:
        val, ok = f'ERROR: {e}', False
    rows.append(dict(macro='\\N' + name, reported=rep, recomputed=val, match=ok, evidence=ev))


c1 = pd.read_csv(RAW + '/exp1_counts.csv')
chk('TshotVQC', lambda: c1[(c1.workflow == 'ps') & (c1.P == 16)].t_shot_analytic.iloc[0] * 1e6, 'raw exp1_counts (n=4, L=2)')
chk('TshotMdiff', lambda: 100 * (c1.t_shot_des / c1.t_shot_analytic - 1).abs().max(), 'raw exp1_counts')
t1 = pd.read_csv(RAW + '/exp1_times.csv'); t1['e'] = (t1.T_eq11_aposteriori - t1.T_des) / t1.T_des * 100
chk('EoneMaxAPETen', lambda: t1[np.isclose(t1.t_sub, 0.01)].e.abs().max(), 'raw exp1_times')
chk('EoneCobMAPEstd', lambda: A2['E1_cobyla_MAPE_denominator_counted_pct'], 'a02 A')
c = c1[c1.workflow == 'cobyla']
chk('EoneCobMaxstd', lambda: (abs(c.circ_eq8_apriori - c.circ_counted) / c.circ_counted).max() * 100, 'raw exp1_counts')
# E2 key comparison family
chk('KeyTests', lambda: A2['E2_tests'], 'a02 C'); chk('KeySig', lambda: A2['E2_sig_holm'], 'a02 C')
chk('KeyNSp', lambda: A2['E2_nonsig'][0][3], 'a02 C')
# E3 families
q = pd.read_json(RAW + '/exp3_quantum_v3.jsonl', lines=True); qf = q[q.final]
cl = pd.read_json(RAW + '/exp3_classical.jsonl', lines=True)
sel = cl[(cl.features == 'pca') & (cl.n == 4)]; sel = sel.loc[sel.groupby(['dataset', 'model', 'seed']).val_acc.idxmax()]
pv, keys = [], []
for ds in ['wbcd', 'wine', 'digits']:
    for mo in ['qkm', 'vqc_cobyla', 'vqc_ps', 'vqc_spsa']:
        a = qf[(qf.dataset == ds) & (qf.model == mo) & (qf.condition == 'base')].set_index('seed').test_acc.sort_index()
        for cm in ['logreg', 'svm_rbf', 'rf', 'gb']:
            b = sel[(sel.dataset == ds) & (sel.model == cm)].set_index('seed').test_acc.loc[a.index]
            pv.append(stats.wilcoxon(a.values, b.values).pvalue); keys.append((ds, mo, cm))
h48 = holm(pv)
chk('ETthreeTests', lambda: len(pv), 'raw'); chk('ETthreePrimary', lambda: sum(k[2] == 'svm_rbf' for k in keys), 'raw (val-selected = RBF-SVM on every dataset)')
for ds, k in [('wbcd', 'W'), ('wine', 'Wi')]:
    chk(f'QKMpSec{k}', lambda ds=ds: h48[keys.index((ds, 'qkm', 'svm_rbf'))], 'raw, Holm over 48')
fs = cl[cl.features == 'full']; fs = fs.loc[fs.groupby(['dataset', 'model', 'seed']).val_acc.idxmax()]
w = fs[(fs.dataset == 'wine') & (fs.model == 'svm_rbf')].test_acc.values
r = stats.bootstrap((w,), np.mean, n_resamples=100000, method='BCa', random_state=np.random.default_rng(1))
chk('WineSVMci', lambda: f'{r.confidence_interval.low:.3f}--{r.confidence_interval.high:.3f}', 'raw, scipy BCa')
tl = stats.t.interval(0.95, len(w) - 1, loc=w.mean(), scale=w.std(ddof=1) / np.sqrt(len(w)))
chk('WineSVMtci', lambda: f'{tl[0]:.3f}--{tl[1]:.3f}', 'raw, t-interval')
vq = qf[qf.model != 'qkm']
chk('LoneMax', lambda: vq[vq.condition == 'L1'].groupby(['dataset', 'model']).test_acc.mean().max(), 'raw')
chk('QeightMax', lambda: vq[(vq.condition == 'q8_ro') & vq.model.isin(['vqc_spsa', 'vqc_cobyla'])].groupby(['dataset', 'model']).test_acc.mean().max(), 'raw')
chk('QeightPSMax', lambda: vq[(vq.condition == 'q8_ro') & (vq.model == 'vqc_ps')].groupby('dataset').test_acc.mean().max(), 'raw')
k3 = pd.read_json(RAW + '/exp3_qkm_timing_v3.jsonl', lines=True)
v2 = pd.read_json(RAW + '/exp3_quantum_v2.jsonl', lines=True); v2 = v2[v2.model == 'qkm']
mm = k3.merge(v2, on=['dataset', 'condition', 'seed'], suffixes=('', '_v2'))
chk('QKMvalShare', lambda: 100 * (mm.host_val_gram_and_selection_s / (mm.host_train_gram_s + mm.host_val_gram_and_selection_s)).median(), 'raw (v3 split timers)', tol=3)
# E4 table 13 cells map to MB macros
tab = pd.read_csv(MAN + '/tables/tab_matched.csv')
w4 = pd.read_csv(PROC + '/exp4_quantum_with_costs_v3.csv')
D = ['base', 'L1', 'L3', 'S128', 'S256', 'S1024']
w4 = w4[w4.condition.isin(D) & w4.seed.isin(range(10)) & ((w4.model == 'qkm') | (~w4.final))].copy()
w4['cfg'] = w4.model + '|' + w4.condition + '|it' + w4.checkpoint.astype(int).astype(str)
w4 = w4[w4.groupby(['dataset', 'cfg']).seed.transform('nunique') == 10]
def mb(ds, C0):
    g = w4[w4.dataset == ds].groupby('cfg').agg(cost=('shots', 'mean'), val=('val_acc', 'mean'), test=('test_acc', 'mean'))
    s = g[g.cost <= C0].sort_values(['val', 'cost'], ascending=[False, True])
    return s.test.iloc[0]
A = pd.read_csv(PROC + '/exp4_matched_budget_curves.csv')
T = pd.read_csv(MAN + '/tables/tab_matched.csv')
for ds, k in [('wbcd', 'W'), ('wine', 'Wi'), ('digits', 'D')]:
    for lev, row in [('lo', 1), ('mid', 2), ('hi', 4)]:
        chk(f'MB{lev}{k}', lambda ds=ds, row=row: mb(ds, T.budget.iloc[row]), 'independent selection, complete seeds')
chk('MBexcluded', lambda: int((pd.read_csv(PROC + '/exp4_quantum_with_costs_v3.csv').pipe(lambda d: d[d.condition.isin(D) & d.seed.isin(range(10)) & ((d.model == 'qkm') | (~d.final))]).assign(cfg=lambda d: d.model + '|' + d.condition + '|it' + d.checkpoint.astype(int).astype(str)).groupby(['dataset', 'cfg']).seed.nunique() < 10).sum()), 'processed')
# E5 uncertainty summaries
rq = pd.read_csv(PROC + '/exp5_rqc.csv')
if 'sigma_lnR_eq15' in rq:
    chk('RQCsigMin', lambda: rq.sigma_lnR_eq15.min(), 'processed'); chk('RQCsigMax', lambda: rq.sigma_lnR_eq15.max(), 'processed')
if 'sigma_lnR_cov' in rq:
    chk('RQCcovRatio', lambda: (rq.sigma_lnR_cov / rq.sigma_lnR_eq15).median(), 'processed')
    chk('RQCcovRatioMin', lambda: (rq.sigma_lnR_cov / rq.sigma_lnR_eq15).min(), 'processed'); chk('RQCcovRatioMax', lambda: (rq.sigma_lnR_cov / rq.sigma_lnR_eq15).max(), 'processed')
ps = pd.read_csv(PROC + '/exp5_psi.csv')
cb = ps[(ps.dataset == 'wbcd') & (ps.model == 'vqc_cobyla')]
chk('PsiCobDepth', lambda: cb[(cb.path == 'depth_L') & (cb.from_pt == 'L1')].psi.iloc[0], 'processed')
chk('PsiCobShotMin', lambda: cb[cb.path == 'shots_S'].psi.min(), 'processed'); chk('PsiCobShotMax', lambda: cb[cb.path == 'shots_S'].psi.max(), 'processed')
# sensitivity
s = pd.read_csv(RAW + '/exp2_sensitivity_v3.csv'); a = s[s.part == 'a']; b = s[s.part == 'b']
chk('SensCthreeTie', lambda: f"{A2['Sens_C3_strict']}/72", 'a02 J')
def eq3(tl):
    g = a[np.isclose(a.t_load, tl) & np.isclose(a.latency, 0.01) & (a.strategy == 'batched')]
    return (abs(g.T_eq3 - g.T_des) / g.T_des * 100).mean() if 'T_eq3' in g else np.nan
if 'T_eq3' in a:
    chk('SensEqThreeZero', lambda: eq3(0.0), 'raw sensitivity'); chk('SensEqThreeTwo', lambda: eq3(0.002), 'raw sensitivity')
def worder():
    g = b.groupby(['t_load', 'latency', 'workflow', 'workers']).T_des.mean().unstack()
    sp = (g[1] / g[8]).unstack()
    return f"{int(((sp.kernel > sp.spsa) & (sp.ps > sp.spsa)).sum())}/{len(sp)}"
chk('Sensworkerorderholds', worder, 'raw sensitivity part b')
df = pd.DataFrame(rows); df.to_csv(OUT + '/a05_macro_crosscheck.csv', index=False)
print(df.to_string()); print('checked', len(df), 'mismatches', int((~df.match.astype(bool)).sum()))
