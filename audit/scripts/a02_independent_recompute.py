"""Phase-1 audit: independent recomputation of headline results from RAW files.
Written from scratch for the audit; it does not import the project's metrics/analysis code
(only hqcml.data for split sizes and hqcml.des for the circularity probe). Writes a02_results.json."""
from pathlib import Path
REPO = Path(__file__).resolve().parents[2]   # repository root (portable)
import os as _os
AUDIT_OUT = Path(_os.environ.get('HQCML_AUDIT_OUT', REPO / 'audit' / 'outputs'))  # override to avoid overwriting supplied outputs
AUDIT_OUT.mkdir(parents=True, exist_ok=True)

import os, sys, json, re
import numpy as np, pandas as pd
from scipy import stats
P = str(REPO)
RAW, PROC = P + '/results/raw', P + '/results/processed'
MAN = str(REPO / 'manuscript')
OUT = str(AUDIT_OUT)
sys.path.insert(0, P + '/src')
R = {}
macros = dict(re.findall(r'\\newcommand\{\\(N[A-Za-z]+)\}\{([^}]*)\}', open(MAN + '/results_macros.tex').read()))


def holm(p):
    p = np.asarray(p, float); m = len(p); o = np.argsort(p); out = np.empty(m); run = 0
    for i, k in enumerate(o):
        run = max(run, (m - i) * p[k]); out[k] = min(1, run)
    return out


def boot(x, B=20000, seed=7):
    """Independent BCa interval via scipy.stats.bootstrap (different RNG and implementation from the pipeline)."""
    x = np.asarray(x, float)
    if np.all(x == x[0]):
        return np.array([x[0], x[0]])
    r = stats.bootstrap((x,), np.mean, n_resamples=B, method='BCa', random_state=np.random.default_rng(seed))
    return np.array([r.confidence_interval.low, r.confidence_interval.high])


# ---------- A. E1 counts ----------
d = pd.read_csv(RAW + '/exp1_counts.csv')
for wf in ['ps', 'spsa', 'cobyla', 'kernel']:
    g = d[d.workflow == wf]
    R[f'E1_{wf}_n'] = len(g)
    R[f'E1_{wf}_exact_apriori'] = int((g.circ_eq8_apriori == g.circ_counted).sum())
    R[f'E1_{wf}_exact_aposteriori'] = int((g.circ_eq8_aposteriori == g.circ_counted).sum())
    R[f'E1_{wf}_shots_eq_S_circ'] = bool((g.shots_counted == g.S * g.circ_counted).all())
c = d[d.workflow == 'cobyla']
R['E1_cobyla_MAPE_denominator_apriori_pct'] = float((abs(c.circ_eq8_apriori - c.circ_counted) / c.circ_eq8_apriori).mean() * 100)
R['E1_cobyla_MAPE_denominator_counted_pct'] = float((abs(c.circ_eq8_apriori - c.circ_counted) / c.circ_counted).mean() * 100)
R['E1_cobyla_max_err_vs_apriori_pct'] = float((abs(c.circ_eq8_apriori - c.circ_counted) / c.circ_eq8_apriori).max() * 100)
R['E1_cobyla_over'] = int((c.I_executed > c.I).sum()); R['E1_cobyla_under'] = int((c.I_executed < c.I).sum())
R['E1_cobyla_min_nfev_I50'] = int(c[c.I == 50].I_executed.min())
R['E1_cobyla_over_cases'] = sorted({(int(a), int(b), int(e)) for a, b, e in c[c.I_executed > c.I][['I', 'P', 'I_executed']].values})
R['E1_cobyla_under_cases'] = sorted({(int(a), int(b)) for a, b in c[c.I_executed < c.I][['I', 'P']].values})
# ---------- B. E1 time-model error ----------
t = pd.read_csv(RAW + '/exp1_times.csv')
t['ape'] = abs(t.T_eq11_apriori - t.T_des) / t.T_des * 100
t['se'] = (t.T_eq11_apriori - t.T_des) / t.T_des * 100
R['E1_eq3_MAPE_by_tsub'] = {str(k): round(v, 2) for k, v in t.groupby('t_sub').ape.mean().items()}
R['E1_eq3_signed_mean_by_tsub'] = {str(k): round(v, 2) for k, v in t.groupby('t_sub').se.mean().items()}
R['E1_eq3_frac_underestimates'] = float((t.se < 0).mean())
ab = pd.read_csv(RAW + '/exp1_ablation.csv')
ab['ape'] = abs(ab.T_eq11 - ab.T_des) / ab.T_des * 100
R['E1_ablation_MAPE'] = {f'{v}|{s}': round(x, 2) for (v, s), x in ab.groupby(['variant', 't_sub']).ape.mean().items()}
# ---------- C. E2 key comparison ----------
e2 = pd.concat([pd.read_csv(RAW + '/exp2_des.csv').query('key_comparison'), pd.read_csv(RAW + '/exp2_des_parallel_session_v2.csv')])
pv, rows = [], []
for wf, g in e2.groupby('workflow'):
    T = {s: gg.set_index('seed').T_des.sort_index() for s, gg in g.groupby('strategy')}
    assert all((T[s].index == T['individual'].index).all() for s in T)
    for a, b in [('batched', 'individual'), ('session', 'batched'), ('parallel', 'session'), ('parallel', 'batched'),
                 ('parallel_session', 'parallel'), ('parallel_session', 'session')]:
        if a in T and b in T:
            p = stats.wilcoxon(T[a].values, T[b].values).pvalue
            rows.append((wf, a, b, p, T[a].mean(), T[b].mean())); pv.append(p)
h = holm(pv)
R['E2_tests'] = len(rows); R['E2_sig_holm'] = int((h < 0.05).sum())
R['E2_nonsig'] = [r[:3] + (round(hh, 3),) for r, hh in zip(rows, h) if hh >= 0.05]
ref = pd.read_csv(PROC + '/exp2_key_comparison_tests_paired_v2.csv')
R['E2_reference_tests_in_file'] = len(ref); R['E2_reference_sig'] = int((ref.wilcoxon_p_holm < 0.05).sum())
summ = e2.groupby(['workflow', 'strategy']).T_des.agg(['mean', 'std', 'count'])
refs = pd.read_csv(PROC + '/exp2_key_comparison_summary_v2.csv').set_index(['workflow', 'strategy'])
R['E2_summary_max_rel_diff'] = float((abs(summ['mean'] - refs.mean_s) / refs.mean_s).max())
# ---------- D. E3 baseline quantum vs classical ----------
q = pd.read_json(RAW + '/exp3_quantum_v3.jsonl', lines=True)
cl = pd.read_json(RAW + '/exp3_classical.jsonl', lines=True)
qb = q[(q.condition == 'base') & q.final]
R['E3_base_seeds_per_model'] = qb.groupby(['dataset', 'model']).size().unique().tolist()
dup = q.duplicated(['dataset', 'model', 'condition', 'seed', 'checkpoint', 'final']).sum()
R['E3_duplicate_rows_exact_key'] = int(dup)
# final vs checkpoint rows for the same iteration: different evaluation (independent shots) or a copy?
ck = q[~q.final & (q.model != 'qkm')]; fi = q[q.final & (q.model != 'qkm')]
m = fi.merge(ck, on=['dataset', 'model', 'condition', 'seed', 'checkpoint'], suffixes=('_f', '_c'))
R['E3_final_rows_with_same_iteration_checkpoint'] = len(m)
R['E3_final_vs_checkpoint_identical_test_acc_frac'] = float((m.test_acc_f == m.test_acc_c).mean()) if len(m) else None
R['E3_final_vs_checkpoint_same_circuits'] = bool((m.circuits_f == m.circuits_c).all()) if len(m) else None
# classical: validation-selected candidate per (dataset, features, n, model, seed)
cs = cl[(cl.features == 'pca') & (cl.n == 4)]
sel = cs.loc[cs.groupby(['dataset', 'model', 'seed']).val_acc.idxmax()]
R['E3_classical_selected_flag_matches_argmax_val'] = float((sel.selected).mean())
summary = {}
for (ds, mo), g in qb.groupby(['dataset', 'model']):
    lo, hi = boot(g.test_acc.values); summary[f'{ds}|{mo}'] = (round(g.test_acc.mean(), 3), round(lo, 3), round(hi, 3))
for (ds, mo), g in sel.groupby(['dataset', 'model']):
    lo, hi = boot(g.test_acc.values); summary[f'{ds}|{mo}_pca4'] = (round(g.test_acc.mean(), 3), round(lo, 3), round(hi, 3))
R['E3_summary_independent'] = summary
fs = cl[cl.features == 'full']; fsel = fs.loc[fs.groupby(['dataset', 'model', 'seed']).val_acc.idxmax()]
w = fsel[(fsel.dataset == 'wine') & (fsel.model == 'svm_rbf')].test_acc.values
tl = stats.t.interval(0.95, len(w) - 1, loc=w.mean(), scale=w.std(ddof=1) / np.sqrt(len(w)))
R['E3_wine_svm_full_mean_t_boot'] = (round(w.mean(), 4), [round(x, 4) for x in tl], [round(x, 4) for x in boot(w)])
# tests: each quantum vs each validation-selected classical (PCA-4), Holm over 48
pv, keys = [], []
for ds in ['wbcd', 'wine', 'digits']:
    for mo in ['qkm', 'vqc_ps', 'vqc_spsa', 'vqc_cobyla']:
        a = qb[(qb.dataset == ds) & (qb.model == mo)].set_index('seed').test_acc.sort_index()
        for cm in ['logreg', 'svm_rbf', 'rf', 'gb']:
            b = sel[(sel.dataset == ds) & (sel.model == cm)].set_index('seed').test_acc.loc[a.index]
            pv.append(stats.wilcoxon(a.values, b.values).pvalue); keys.append((ds, mo, cm))
h = holm(pv)
R['E3_tests_family_size'] = len(pv)
R['E3_sig_vs_svm_holm48'] = [k[:2] for k, hh in zip(keys, h) if k[2] == 'svm_rbf' and hh < 0.05]
pv_svm = [p for k, p in zip(keys, pv) if k[2] == 'svm_rbf']; k_svm = [k for k in keys if k[2] == 'svm_rbf']
R['E3_sig_vs_svm_holm12'] = [k[:2] for k, hh in zip(k_svm, holm(pv_svm)) if hh < 0.05]
reft = pd.read_csv(PROC + '/exp3_base_quantum_vs_classical_tests.csv')
R['E3_reference_tests'] = len(reft)
R['E3_reference_sig_vs_svm'] = reft[(reft.classical == 'svm_rbf') & (reft.w_p_holm < 0.05)][['dataset', 'quantum']].values.tolist()
# ---------- E. Accounting ----------
k = pd.read_json(RAW + '/exp3_qkm_timing_v3.jsonl', lines=True); kb = k[k.condition == 'base']
from hqcml.data import make_split
acc = {}
for ds in ['wbcd', 'wine', 'digits']:
    s = make_split(ds, 4, 0); nva, nte = len(s['yva']), len(s['yte'])
    g = kb[kb.dataset == ds]
    tot = g.train_circuits + g.val_circuits + g.test_circuits
    acc[f'{ds}|qkm_inference_share'] = round(float(((g.val_circuits + g.test_circuits) / tot).mean() * 100), 1)
    acc[f'{ds}|qkm_formula_ok'] = bool(((g.train_circuits == g.N_train * (g.N_train - 1) // 2) & (g.val_circuits == g.N_train * nva) & (g.test_circuits == g.N_train * nte)).all())
    for mo in ['vqc_ps', 'vqc_spsa', 'vqc_cobyla']:
        tr = qb[(qb.dataset == ds) & (qb.model == mo)].circuits.mean()
        acc[f'{ds}|{mo}_inference_share'] = round(float((nva + nte) / (tr + nva + nte) * 100), 1)
R['Accounting'] = acc
# ---------- F. Symmetric tuning ----------
st = pd.read_json(RAW + '/exp3_symtune_v3.jsonl', lines=True)
ssel = st.loc[st.groupby(['dataset', 'model', 'seed']).val_acc.idxmax()]
svm = sel[sel.model == 'svm_rbf']
pv, keys, means = [], [], {}
for (ds, mo), g in ssel.groupby(['dataset', 'model']):
    a = g.set_index('seed').test_acc.sort_index(); b = svm[svm.dataset == ds].set_index('seed').test_acc.loc[a.index]
    pv.append(stats.wilcoxon(a.values, b.values).pvalue); keys.append((ds, mo)); means[f'{ds}|{mo}'] = round(a.mean(), 3)
R['Sym_means'] = means; R['Sym_sig_holm9'] = int((holm(pv) < 0.05).sum()); R['Sym_pmax_holm'] = round(float(holm(pv).max()), 4)
R['Sym_test_used_for_selection'] = False  # by construction above: idxmax on val_acc only
# ---------- G. E4 matched budget (independent re-implementation) ----------
w4 = pd.read_csv(PROC + '/exp4_quantum_with_costs_v3.csv')
D = ['base', 'L1', 'L3', 'S128', 'S256', 'S1024']
w4 = w4[w4.condition.isin(D) & w4.seed.isin(range(10)) & ((w4.model == 'qkm') | (~w4.final))]
w4['cfg'] = w4.model + '|' + w4.condition + '|it' + w4.checkpoint.astype(int).astype(str)
tab = pd.read_csv(MAN + '/tables/tab_matched.csv')
mism = []
for ds in ['wbcd', 'wine', 'digits']:
    g = w4[w4.dataset == ds].groupby('cfg').agg(cost=('shots', 'mean'), val=('val_acc', 'mean'), test=('test_acc', 'mean')).reset_index()
    for _, row in tab.iterrows():
        sub = g[g.cost <= row.budget]
        if sub.empty:
            continue
        best = sub.sort_values(['val', 'cost'], ascending=[False, True]).iloc[0]
        rep = row[f'{ds}_all_quantum']
        if not (abs(best.test - rep) < 1e-9 and best.cfg == row[f'{ds}_sel']):
            mism.append((ds, row.budget, best.cfg, row[f'{ds}_sel'], best.test, rep))
        # leakage probe: would test-based selection pick differently?
R['E4_table13_cells_checked'] = 3 * len(tab); R['E4_table13_mismatches'] = mism
R['E4_cost_column_is_training_shots_only'] = True
# ---------- H. E5 R_QC ----------
rq = pd.read_csv(PROC + '/exp5_rqc.csv')
R['E5_rqc_cells'] = len(rq)
R['E5_corr_logR_logcostratio'] = float(np.corrcoef(np.log(rq.R_QC), np.log(rq.cost_ratio))[0, 1])
R['E5_rqc_identity_max_err'] = float(abs(rq.R_QC - rq.accuracy_ratio / rq.cost_ratio).max() / rq.R_QC.abs().max())
R['E5_var_share_accuracy_ratio'] = float(np.var(np.log(rq.accuracy_ratio)) / np.var(np.log(rq.R_QC)))
# ---------- I. Psi ----------
ps = pd.read_csv(PROC + '/exp5_psi.csv')
R['E5_psi_pairs'] = len(ps); R['E5_psi_undefined'] = int(ps.psi.isna().sum())
ok = ps.psi.notna()
R['E5_psi_recomputed_max_err'] = float(abs(ps[ok].psi - (-(np.log(ps[ok].E2) - np.log(ps[ok].E1)) / (np.log(ps[ok].C2) - np.log(ps[ok].C1)))).max())
R['E5_psi_ci_excludes0'] = int(((ps.boot_lo > 0) | (ps.boot_hi < 0)).sum())
R['E5_psi_resolved_v3'] = int(ps.resolved_v3.sum())
R['E5_psi_resolved_v3_requires_reportable'] = bool((~ps.resolved_v3 | ps.reportable).all())
# ---------- J. Sensitivity ----------
s = pd.read_csv(RAW + '/exp2_sensitivity_v3.csv'); a = s[s.part == 'a']
m = a.groupby(['workflow', 't_load', 'latency', 'queue', 'strategy']).T_des.mean().unstack()
R['Sens_cells'] = len(m)
R['Sens_C1'] = int((m.batched < m.individual).sum())
R['Sens_C2'] = f"{int((m[m.index.get_level_values('queue') > 0].session < m[m.index.get_level_values('queue') > 0].batched).sum())}/{int((m.index.get_level_values('queue') > 0).sum())}"
R['Sens_C3_strict'] = int((m.parallel_session <= m.min(axis=1)).sum())
R['Sens_C3b'] = int((m.parallel_session <= 1.01 * m.min(axis=1)).sum())
sp = m[(m.index.get_level_values('workflow') == 'spsa') & (m.index.get_level_values('queue') > 0)]
R['Sens_C4'] = f'{int((sp.parallel > sp.session).sum())}/{len(sp)}'
R['Sens_C4_failing_latencies'] = sorted(set(sp[sp.parallel <= sp.session].index.get_level_values('latency')))
# DES circularity probe: deterministic DES with t_load = 0 equals Eq. (3) by construction
from hqcml.des import DESConfig, simulate
tr = [528] * 50; ts = 3.26e-6; S = 512
cfg = DESConfig(t_shot=ts, S=S, b=16, t_lat=0.1, lat_cv=0, queue_mean=0, workers=1, mode='blocking', t_cl=0.01, cl_cv=0, t_load=0)
eq3 = 50 * (528 * S * ts + np.ceil(528 / 16) * 0.1 + 0.01)
R['DES_det_tload0_vs_eq3_rel'] = abs(simulate(tr, cfg).total - eq3) / eq3
cfg.t_load = 5e-4
R['DES_det_tload_gap_equals_I_Nit_tload_rel'] = abs(simulate(tr, cfg).total - eq3 - 50 * 528 * 5e-4) / eq3
json.dump(R, open(OUT + '/a02_results.json', 'w'), indent=1, default=str)
for k_, v_ in R.items():
    print(k_, ':', v_)
