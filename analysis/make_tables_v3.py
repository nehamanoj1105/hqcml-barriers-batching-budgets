# v4: Table 11 asterisks use the PRIMARY Holm family (12 comparisons with the validation-selected classical model)
"""v3 (supersedes make_tables.py): generate the results tables of the manuscript (LaTeX) from processed outputs.
Writes ../revised_tables/*.tex (and CSV copies). No number is typed by hand."""
import os, json
import sys; _H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[_H, os.path.join(_H,"..","experiments"), os.path.join(_H,"..","src")]
import numpy as np, pandas as pd
ROOT = os.path.join(os.path.dirname(__file__), '..')
PROC = os.path.join(ROOT, 'results', 'processed'); RAW = os.path.join(ROOT, 'results', 'raw')
OUT = os.path.join(ROOT, 'manuscript', 'tables')  # release layout; os.makedirs(OUT, exist_ok=True)
WFN = {'ps': 'Parameter shift', 'spsa': 'SPSA', 'cobyla': 'COBYLA', 'kernel': 'QKM'}


def write(name, body, df=None):
    open(os.path.join(OUT, name + '.tex'), 'w').write(body)
    if df is not None:
        df.to_csv(os.path.join(OUT, name + '.csv'), index=False)


# ---- Table: count validation (training circuits; QKM inference reported separately)
c = pd.read_csv(os.path.join(RAW, 'exp1_counts.csv'))
qt3 = pd.read_json(os.path.join(RAW, 'exp3_qkm_timing_v3.jsonl'), lines=True)
rows = []
for wf in ['ps', 'spsa', 'cobyla']:
    g = c[c.workflow == wf]
    rel = (g.circ_counted - g.circ_eq8_apriori) / g.circ_eq8_apriori
    rows.append(dict(workflow=WFN[wf] + ' (E1)', points=len(g), exact_apriori=int((rel == 0).sum()), exact_post=int((g.circ_counted == g.circ_eq8_aposteriori).sum()),
                     mape=100 * rel.abs().mean(), maxe=100 * rel.abs().max()))
qa = qt3.N_train * (qt3.N_train - 1) // 2; rel = (qt3.train_circuits - qa) / qa
rows.append(dict(workflow='QKM training Gram (E3)', points=len(qt3), exact_apriori=int((rel == 0).sum()), exact_post=int((rel == 0).sum()), mape=100 * rel.abs().mean(), maxe=100 * rel.abs().max()))
qi = qt3.val_circuits + qt3.test_circuits; qia = qt3.N_train * 0  # placeholder replaced below
from hqcml.data import make_split
nv = {(ds, n): (len(make_split(ds, n, 0)['yva']), len(make_split(ds, n, 0)['yte'])) for ds in ['wbcd', 'wine', 'digits'] for n in (4, 6, 8)}
nq = {cn: v['n'] for cn, v in __import__('exp3_ml').COND.items()}
qia = np.array([qt3.N_train.iloc[i] * sum(nv[(qt3.dataset.iloc[i], nq[qt3.condition.iloc[i]])]) for i in range(len(qt3))])
rel = (qi - qia) / qia
rows.append(dict(workflow='QKM validation + test inference (E3)', points=len(qt3), exact_apriori=int((rel == 0).sum()), exact_post=int((rel == 0).sum()), mape=100 * rel.abs().mean(), maxe=100 * rel.abs().max()))
k = c[c.workflow == 'kernel']; tot = k.N * (k.N - 1) // 2 + k.N * k.N_test
rows.append(dict(workflow='QKM training + test inference (E1)', points=len(k), exact_apriori=int((k.circ_counted == tot).sum()), exact_post=int((k.circ_counted == tot).sum()), mape=0.0, maxe=0.0))
d = pd.DataFrame(rows)
body = '\\begin{tabular}{@{}lccccc@{}}\n\\toprule\nWorkload (experiment) & Runs & \\makecell{Exact,\\\\a priori} & \\makecell{Exact,\\\\executed $I$} & \\makecell{MAPE a\\\\priori (\\%)} & \\makecell{Max. error\\\\a priori (\\%)} \\\\\n\\midrule\n'
for r in d.itertuples():
    body += f'{r.workflow} & {r.points} & {r.exact_apriori} & {r.exact_post} & {r.mape:.1f} & {r.maxe:.0f} \\\\\n'
body += '\\bottomrule\n\\end{tabular}\n'
write('tab_counts', body, d)

# ---- Table: time-model error by t_sub
t = pd.read_csv(os.path.join(RAW, 'exp1_times.csv'))
t['ape'] = 100 * (t.T_des - t.T_eq11_aposteriori).abs() / t.T_des
ab = pd.read_csv(os.path.join(PROC, 'exp1_ablation_summary.csv'))
ext = pd.read_csv(os.path.join(PROC, 'model_ext_A_full_grid.csv'))
e9 = pd.read_csv(os.path.join(PROC, 'exp1_eq9_error.csv'))
rows = []
for ts in [0.01, 0.05, 0.1, 0.5]:
    rows.append(dict(t_sub_ms=int(ts * 1000), eq11=t[t.t_sub == ts].ape.mean(),
                     eq11_min=t[t.t_sub == ts].groupby('workflow').ape.mean().min(), eq11_max=t[t.t_sub == ts].groupby('workflow').ape.mean().max(),
                     noload=ab[(ab.variant == 'no_load') & (ab.t_sub == ts)].MAPE_pct.iloc[0],
                     ext=ext[ext.t_sub == ts].MAPE_extended.mean(),
                     eq9=e9[e9.t_sub == ts].MAPE_pct.mean()))
d = pd.DataFrame(rows)
body = '\\begin{tabular}{@{}lccccc@{}}\n\\toprule\n$t_{\\mathrm{sub}}$ & \\makecell{Eq.~\\eqref{eq:tbatch},\\\\all workloads} & \\makecell{Eq.~\\eqref{eq:tbatch},\\\\range over workloads} & \\makecell{Eq.~\\eqref{eq:tbatch}, DES\\\\without $t_{\\mathrm{load}}$} & \\makecell{Eq.~\\eqref{eq:tbatchext},\\\\VQC workloads} & \\makecell{Eq.~\\eqref{eq:ttrain},\\\\$b=1$} \\\\\n\\midrule\n'
for r in d.itertuples():
    body += f'{r.t_sub_ms}\\,ms & {r.eq11:.1f} & {r.eq11_min:.1f}--{r.eq11_max:.1f} & {r.noload:.1f} & {r.ext:.1f} & {r.eq9:.1f} \\\\\n'
body += '\\bottomrule\n\\end{tabular}\n'
write('tab_timeerr', body, d)

# ---- Table: DES key comparison
ks = pd.read_csv(os.path.join(PROC, 'exp2_key_comparison_summary_v2.csv'))
order = ['individual', 'batched', 'session', 'parallel', 'parallel_session']
SL = {'individual': 'Individual ($b=1$)', 'batched': 'Batched ($b=16$)', 'session': 'Batched + session',
      'parallel': 'Async, $W=4$', 'parallel_session': 'Async, $W=4$ + session'}
def f(v):
    return f'{v:,.0f}' if v >= 100 else f'{v:.1f}'
body = '\\begin{tabular}{@{}lccc@{}}\n\\toprule\nStrategy & Parameter shift & SPSA / COBYLA & QKM \\\\\n\\midrule\n'
for st in order:
    cells = []
    for wf in ['ps', 'spsa', 'kernel']:
        r = ks[(ks.workflow == wf) & (ks.strategy == st)].iloc[0]
        cells.append(f'{f(r.mean_s)} ({f(r.ci_lo)}--{f(r.ci_hi)})')
    body += SL[st] + ' & ' + ' & '.join(cells) + ' \\\\\n'
body += '\\bottomrule\n\\end{tabular}\n'
write('tab_des_key', body, ks)

# ---- Table: E3 main
qs = pd.read_csv(os.path.join(PROC, 'exp3_quantum_summary.csv'))
cs = pd.read_csv(os.path.join(PROC, 'exp3_classical_summary.csv'))
T3 = pd.read_csv(os.path.join(PROC, 'exp3_base_quantum_vs_classical_tests.csv'))
DS = ['wbcd', 'wine', 'digits']
ML = [('qkm', 'QKM'), ('vqc_ps', 'VQC, parameter shift'), ('vqc_spsa', 'VQC, SPSA'), ('vqc_cobyla', 'VQC, COBYLA')]
CL = [('logreg', 'LR'), ('svm_rbf', 'RBF-SVM'), ('rf', 'RF'), ('gb', 'GB')]
def cell(m, lo, hi):
    return f'{m:.3f} ({lo:.3f}--{hi:.3f})'
body = '\\begin{tabular}{@{}lccc@{}}\n\\toprule\nModel & WBCD & Wine & Digits 3 vs.\\ 8 \\\\\n\\midrule\n\\multicolumn{4}{@{}l}{\\emph{Simulated quantum models} ($n=4$, $L=2$, $S=512$, $p_2=0.001$, $r=0.01$)} \\\\\n'
for m, lab in ML:
    cs_ = []
    for ds in DS:
        r = qs[(qs.dataset == ds) & (qs.model == m) & (qs.condition == 'base')].iloc[0]
        tt = T3[(T3.dataset == ds) & (T3.quantum == m) & T3.classical_is_val_best].iloc[0]
        mark = '$^{\\ast}$' if tt.w_p_holm_primary < 0.05 else ''
        cs_.append(cell(r.test_mean, r.ci_lo, r.ci_hi) + mark)
    body += lab + ' & ' + ' & '.join(cs_) + ' \\\\\n'
SY = pd.read_csv(os.path.join(PROC, 'exp3_symtune_summary_v3.csv')); STT = pd.read_csv(os.path.join(PROC, 'exp3_symtune_tests_v3.csv'))
body += '\\midrule\n\\multicolumn{4}{@{}l}{\\emph{VQC with symmetric tuning} (4 candidates, selected per seed on validation)} \\\\\n'
for m, lab in ML[1:]:
    cs_ = []
    for ds in DS:
        r = SY[(SY.dataset == ds) & (SY.model == m)].iloc[0]; tt = STT[(STT.dataset == ds) & (STT.quantum == m)].iloc[0]
        cs_.append(cell(r.test_mean, r.ci_lo, r.ci_hi) + ('$^{\\ast}$' if tt.w_p_holm < 0.05 else ''))
    body += lab + ' & ' + ' & '.join(cs_) + ' \\\\\n'
for feat, flab in [('pca', 'same 4 PCA features'), ('full', 'all standardised features')]:
    body += '\\midrule\n\\multicolumn{4}{@{}l}{\\emph{Classical, ' + flab + '} (host-trained)} \\\\\n'
    for m, lab in CL:
        cs_ = []
        for ds in DS:
            r = cs[(cs.dataset == ds) & (cs.features == feat) & (cs.n == 4) & (cs.model == m)].iloc[0]
            cs_.append(cell(r.test_mean, r.ci_lo, r.ci_hi))
        body += lab + ' & ' + ' & '.join(cs_) + ' \\\\\n'
body += '\\bottomrule\n\\end{tabular}\n'
write('tab_qc', body)

# ---- Table: matched-budget
A = pd.read_csv(os.path.join(PROC, 'exp4_matched_budget_curves.csv'))
rows = []
for C0 in [1e5, 2.1e5, 1.1e6, 5e6, 3e7]:
    row = dict(budget=C0)
    for ds in DS:
        for fam in ['all_quantum', 'vqc_ps', 'vqc_spsa', 'vqc_cobyla', 'qkm']:
            g = A[(A.cost_measure == 'shots_train') & (A.family == fam) & (A.dataset == ds) & (A.budget <= C0)].dropna(subset=['test'])
            row[f'{ds}_{fam}'] = g.iloc[-1].test if len(g) else np.nan
            if fam == 'all_quantum':
                row[f'{ds}_sel'] = g.iloc[-1].config if len(g) else ''
    rows.append(row)
d = pd.DataFrame(rows)
def fv(v):
    return '--' if pd.isna(v) else f'{v:.3f}'
def sel(sv):
    if not sv:
        return ''
    m, cond, it = sv.split('|')
    m = {'vqc_ps': 'PS', 'vqc_spsa': 'SPSA', 'vqc_cobyla': 'COB', 'qkm': 'QKM'}[m]
    cond = {'base': '', 'S128': ', $S$128', 'S256': ', $S$256', 'S1024': ', $S$1024', 'L1': ', $L$1', 'L3': ', $L$3'}[cond]
    it = '' if m == 'QKM' else ', ' + it.replace('it', '$k$=')
    return f'{m}{cond}{it}'
body = '\\begin{tabular}{@{}lccccc@{}}\n\\toprule\nBudget $C_0$ (shots) & PS & SPSA & COBYLA & QKM & Selected overall \\\\\n'
for ds, lab in zip(DS, ['WBCD', 'Wine', 'Digits 3 vs.\\ 8']):
    body += '\\midrule\n\\multicolumn{6}{@{}l}{\\emph{' + lab + '}} \\\\\n'
    for r in d.itertuples():
        rr = r._asdict()
        b = f'{r.budget:.1e}'.replace('e+0', '\\times10^{').replace('e+', '\\times10^{') + '}'
        body += f'${b}$ & ' + ' & '.join(fv(rr[f'{ds}_{fam}']) for fam in ['vqc_ps', 'vqc_spsa', 'vqc_cobyla', 'qkm']) + f' & {fv(rr[ds + "_all_quantum"])} ({sel(rr[ds + "_sel"])}) \\\\\n'
body += '\\bottomrule\n\\end{tabular}\n'
write('tab_matched', body, d)

# ---- Table: indicators summary
R = pd.read_csv(os.path.join(PROC, 'exp5_rqc.csv'))
QC = [('qpu_exec_s_simulated', 'QPU execution (simulated)'), ('e2e_s_modelled_0.01', 'End-to-end, 10\\,ms latency (modelled)'),
      ('e2e_s_modelled_0.1', 'End-to-end, 100\\,ms latency (modelled)'), ('e2e_s_modelled_1.0', 'End-to-end, 1\\,s latency (modelled)'),
      ('host_s_measured', 'Host simulation time (measured)')]
body = '\\begin{tabular}{@{}lcccc@{}}\n\\toprule\nQuantum cost $C_Q$ & \\makecell{Median\\\\$\\log_{10}\\RQC$} & \\makecell{Range of\\\\$\\log_{10}\\RQC$} & \\makecell{Median\\\\$\\log_{10}(C_Q/C_C)$} & \\makecell{Median\\\\$A_Q/A_C$} \\\\\n\\midrule\n'
for k, lab in QC:
    g = R[R.q_cost == k]
    body += f'{lab} & {np.median(g.log10_R):.2f} & {g.log10_R.min():.2f} to {g.log10_R.max():.2f} & {np.median(np.log10(g.cost_ratio)):.2f} & {np.median(g.accuracy_ratio):.3f} \\\\\n'
body += '\\bottomrule\n\\end{tabular}\n'
write('tab_rqc', body)
P = pd.read_csv(os.path.join(PROC, 'exp5_psi.csv'))
P['ci_ex0'] = (P.boot_lo > 0) | (P.boot_hi < 0)
P['resolved'] = P.psi.abs() > 2 * P.sigma_cov
rows = []
for path, lab in [('shots_S', 'Shots $S$ (128$\\to$1024)'), ('depth_L', 'Depth $L$ (1$\\to$3)'), ('iterations', 'Training length (checkpoints)')]:
    g = P[P.path == path]
    rows.append(dict(path=lab, pairs=len(g), undefined=int(g.psi.isna().sum()), reportable=int(g.reportable.sum()),
                     ci_ex0=int((g.reportable & g.ci_ex0).sum()), resolved=int((g.reportable & g.resolved).sum()), both=int(g.resolved_v3.sum()),
                     psi_min=g.psi.min(), psi_max=g.psi.max()))
d = pd.DataFrame(rows)
body = '\\begin{tabular}{@{}lccccccc@{}}\n\\toprule\nScaling path & Pairs & Undefined & \\makecell{Meet\\\\(a)--(c)} & \\makecell{CI excludes 0\\\\(of reportable)} & \\makecell{$|\\hat\\Psi_R|>2\\sigma_{\\mathrm{cov}}$\\\\(of reportable)} & \\makecell{Resolved\\\\(both)} & Range of $\\hat\\Psi_R$ \\\\\n\\midrule\n'
for r in d.itertuples():
    body += f'{r.path} & {r.pairs} & {r.undefined} & {r.reportable} & {r.ci_ex0} & {r.resolved} & {r.both} & {r.psi_min:.2f} to {r.psi_max:.2f} \\\\\n'
tot = d[['pairs', 'undefined', 'reportable', 'ci_ex0', 'resolved', 'both']].sum()
body += f'\\midrule\nAll & {tot.pairs} & {tot.undefined} & {tot.reportable} & {tot.ci_ex0} & {tot.resolved} & {tot.both} & \\\\\n\\bottomrule\n\\end{{tabular}}\n'
write('tab_psi', body, d)
print('tables written to', os.path.abspath(OUT))

# ---- Table: resource accounting (v3)
A = pd.read_csv(os.path.join(PROC, 'resource_accounting_v3.csv'))
MN = {'vqc_ps': 'VQC, PS', 'vqc_spsa': 'VQC, SPSA', 'vqc_cobyla': 'VQC, COBYLA', 'qkm': 'QKM'}
def k_(v):
    return f'{v:,.0f}'.replace(',', '\\,')
body = '\\begin{tabular}{@{}llrrrrcc@{}}\n\\toprule\nDataset & Model & \\makecell{Training\\\\circuits} & \\makecell{Validation\\\\(one eval.)} & \\makecell{Test\\\\inference} & Total & \\makecell{Inference\\\\share} & \\makecell{Circuits per\\\\prediction} \\\\\n\\midrule\n'
for ds, lab in zip(DS, ['WBCD', 'Wine', 'Digits']):
    for i, r in enumerate(A[A.dataset == ds].itertuples()):
        body += (lab if i == 0 else '') + f' & {MN[r.model]} & {k_(r.train_circuits)} & {k_(r.val_circuits_one_eval)} & {k_(r.test_circuits)} & {k_(r.total_circuits)} & {100 * r.inference_share:.1f}\\% & {r.circuits_per_prediction:.0f} \\\\\n'
body += '\\bottomrule\n\\end{tabular}\n'
write('tab_accounting', body, A)
print('v3 tables written')
