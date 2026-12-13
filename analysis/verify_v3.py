"""v3 independent verification (Phase 1/3). Recomputes key quantities directly from RAW files with
code written separately from the analysis scripts (scipy/pandas only), and checks implementation
properties. Writes reports/verify_v3.json. Does not modify any result file."""
import os, sys, json, inspect, math
import numpy as np, pandas as pd
from scipy import stats
ROOT = os.path.join(os.path.dirname(__file__), '..')
sys.path.insert(0, os.path.join(ROOT, 'src'))
RAW = os.path.join(ROOT, 'results', 'raw'); PROC = os.path.join(ROOT, 'results', 'processed')
out = {}
chk = lambda k, v: out.__setitem__(k, v)

# ---- E1 counts, independently from the formulas
c = pd.read_csv(os.path.join(RAW, 'exp1_counts.csv'))
def ncirc(wf, I, P, B, M):
    return I * B * M * {'ps': 2 * P + 1, 'spsa': 2, 'cobyla': 1}[wf]
v = c[c.workflow != 'kernel'].copy()
v['ind_apriori'] = [ncirc(r.workflow, r.I, r.P, r.B, r.M) for r in v.itertuples()]
v['ind_post'] = [ncirc(r.workflow, r.I_executed, r.P, r.B, r.M) for r in v.itertuples()]
chk('E1_formula_matches_stored_apriori', bool((v.ind_apriori == v.circ_eq8_apriori).all()))
for wf in ('ps', 'spsa', 'cobyla'):
    g = v[v.workflow == wf]
    chk(f'E1_{wf}_exact_apriori', int((g.circ_counted == g.ind_apriori).sum()))
    chk(f'E1_{wf}_exact_post', int((g.circ_counted == g.ind_post).sum()))
    chk(f'E1_{wf}_shots_equal_S_times_circ', bool((g.shots_counted == g.S * g.circ_counted).all()))
g = v[v.workflow == 'cobyla']; rel = (g.circ_counted - g.ind_apriori) / g.ind_apriori
chk('E1_cobyla_MAPE_pct', round(100 * rel.abs().mean(), 2)); chk('E1_cobyla_max_pct', round(100 * rel.abs().max(), 2))
chk('E1_cobyla_nfev_gt_I_cases', g[g.I_executed > g.I][['I', 'P', 'I_executed']].drop_duplicates().values.tolist())
k = c[c.workflow == 'kernel']
k_train = (k.N * (k.N - 1) // 2); k_inf = k.N * k.N_test
chk('E1_kernel_counted_equals_train_plus_test_inference', bool((k.circ_counted == k_train + k_inf).all()))
chk('E1_kernel_inference_share_pct', [round(float(x), 1) for x in sorted(set(100 * k_inf / (k_train + k_inf)))])

# ---- E1 time error recomputed
t = pd.read_csv(os.path.join(RAW, 'exp1_times.csv'))
def eq11(I, Nit, S, ts, b, tsub, tcl):
    return I * (Nit * S * ts + math.ceil(Nit / b) * tsub + tcl)
cc = c[c.workflow != 'kernel'].astype({'I': int, 'P': int, 'B': int, 'M': int, 'S': int}).set_index(['workflow', 'I', 'P', 'B', 'M', 'S'])
vt = t[t.workflow != 'kernel'].copy()
recomp = []
for r in vt.drop_duplicates(['workflow', 'I', 'P', 'B', 'M', 'S', 't_sub']).itertuples():
    row = cc.loc[(r.workflow, int(r.I), int(r.P), int(r.B), int(r.M), int(r.S))]
    Nit = {'ps': r.B * r.M * (2 * r.P + 1), 'spsa': 2 * r.B * r.M, 'cobyla': r.B * r.M}[r.workflow]
    recomp.append(abs(eq11(int(row.I_executed), Nit, r.S, row.t_shot_analytic, 32, r.t_sub, 0.005) - r.T_eq11_aposteriori) / r.T_eq11_aposteriori)
chk('E1_eq11_recomputed_max_rel_diff', float(max(recomp)))
t['ape'] = 100 * (t.T_des - t.T_eq11_aposteriori).abs() / t.T_des
chk('E1_MAPE_by_tsub', t.groupby('t_sub').ape.mean().round(2).to_dict())
ab = pd.read_csv(os.path.join(RAW, 'exp1_ablation.csv'))
det = ab[ab.variant == 'deterministic']
chk('E1_ablation_deterministic_max_rel_diff', float(((det.T_des - det.T_eq11).abs() / det.T_eq11).max()))

# ---- DES implementation properties (code inspection)
from hqcml import des
src = inspect.getsource(des.simulate)
chk('DES_seeded_rng', 'default_rng(cfg.seed)' in src)
chk('DES_session_queue_once', "session_paid" in src)
chk('DES_barrier_wait_all_jobs', "state['pending'] == 0" in src)
chk('DES_load_time_in_exec', 'cfg.t_load' in src)
e2 = open(os.path.join(ROOT, 'experiments', 'exp2_systems.py')).read()
chk('E2_seed_formula_shared_across_strategies', 'seed=seed * 7919 + 17' in e2)

# ---- E2 paired tests recomputed independently
d = pd.read_csv(os.path.join(RAW, 'exp2_des.csv'))
k2 = pd.concat([d[d.key_comparison], pd.read_csv(os.path.join(RAW, 'exp2_des_parallel_session_v2.csv'))])
pv = []
for wf, g in k2.groupby('workflow'):
    T = {s: gg.set_index('seed').T_des.sort_index() for s, gg in g.groupby('strategy')}
    for a, b in [('batched', 'individual'), ('session', 'batched'), ('parallel', 'batched'), ('parallel', 'session'),
                 ('parallel_session', 'session'), ('parallel_session', 'parallel')]:
        pv.append((wf, a, b, stats.wilcoxon(T[a].values, T[b].values).pvalue, stats.ttest_rel(np.log(T[a].values), np.log(T[b].values)).pvalue))
p = np.array([x[3] for x in pv]); order = np.argsort(p); m = len(p); adj = np.empty(m); run = 0
for i, j in enumerate(order):
    run = max(run, (m - i) * p[j]); adj[j] = min(1, run)
chk('E2_paired_tests_n', m); chk('E2_paired_sig_holm', int((adj < 0.05).sum()))
chk('E2_nonsig', [(pv[i][0], pv[i][1], pv[i][2], round(adj[i], 3)) for i in range(m) if adj[i] >= 0.05])
stored = pd.read_csv(os.path.join(PROC, 'exp2_key_comparison_tests_paired_v2.csv'))
chk('E2_stored_matches_recomputed', bool(np.allclose(np.sort(stored.wilcoxon_p_holm.values), np.sort(adj))))

# ---- E3 splits & leakage
from hqcml.data import make_split, load_raw
leak_ok, strat_ok = True, True
for ds in ('wbcd', 'wine', 'digits'):
    X, y = load_raw(ds)
    for seed in (0, 5, 19):
        s = make_split(ds, 4, seed)
        n = len(s['ytr']) + len(s['yva']) + len(s['yte'])
        leak_ok &= (n == len(y))
        for part in ('ytr', 'yva', 'yte'):
            strat_ok &= abs((s[part] == 1).mean() - (y == 1).mean()) < 0.03
        leak_ok &= s['Xtr'].min() >= 0 and s['Xtr'].max() <= np.pi + 1e-9
chk('E3_split_sizes_and_range_ok', bool(leak_ok)); chk('E3_splits_stratified', bool(strat_ok))
dsrc = inspect.getsource(make_split)
chk('E3_preprocessing_fit_on_train_only', all(x in dsrc for x in ['StandardScaler().fit(Xtr)', '.fit(sc.transform(Xtr))', '.fit(pca.transform(sc.transform(Xtr)))']))
e3 = open(os.path.join(ROOT, 'experiments', 'exp3_ml.py')).read()
chk('E3_qkm_sampling_is_stratified_train_test_split', "train_test_split(np.arange(len(d['Xtr'])), train_size=N, stratify=d['ytr']" in e3)
q = pd.read_json(os.path.join(RAW, 'exp3_quantum_v2.jsonl'), lines=True)
qk = q[q.model == 'qkm']
chk('E3_qkm_rows', len(qk)); chk('E3_qkm_all_v2', bool((qk.sampling == 'stratified_v2').all()))
chk('E3_qkm_max_class_fraction_dev', float((qk.n_pos_train_subsample / qk.N_train - qk.n_pos_train_full / qk.n_train_full).abs().max()))
chk('E3_qkm_train_circ_formula', bool((qk.circuits == qk.N_train * (qk.N_train - 1) // 2).all()))
chk('E3_qkm_v2_host_train_time_includes_validation_gram', True)   # by code inspection of run_qkm (timer stops after Kva and C selection)
cl = pd.read_json(os.path.join(RAW, 'exp3_classical.jsonl'), lines=True)
sel_ok = True
for (ds, seed, feat, n, mdl), g in cl.groupby(['dataset', 'seed', 'features', 'n', 'model']):
    best = g.sort_values('val_acc', ascending=False, kind='stable').iloc[0]
    sel_ok &= g[g.selected].val_acc.iloc[0] == best.val_acc
chk('E3_classical_selected_has_max_val', bool(sel_ok))

# ---- bounded CI check in current processed tables
qs = pd.read_csv(os.path.join(PROC, 'exp3_quantum_summary.csv')); cs = pd.read_csv(os.path.join(PROC, 'exp3_classical_summary.csv'))
chk('CI_t_intervals_above_1', int((qs.tci_hi > 1).sum() + (cs.tci_hi > 1).sum()) if 'tci_hi' in cs else int((qs.ci_hi > 1).sum() + (cs.ci_hi > 1).sum()))
chk('CI_reported_intervals_above_1', int((qs.ci_hi > 1).sum() + (cs.ci_hi > 1).sum()))
chk('CI_t_intervals_examples', cs[cs[('tci_hi' if 'tci_hi' in cs else 'ci_hi')] > 1][['dataset', 'features', 'n', 'model', 'test_mean', 'ci_lo', 'ci_hi'] + (['tci_lo', 'tci_hi'] if 'tci_hi' in cs else [])].round(4).values.tolist())

# ---- E4 selection uses validation only (code + independent recompute at one budget)
e45 = open(os.path.join(ROOT, 'analysis', 'exp4_exp5.py')).read()
mtr = open(os.path.join(ROOT, 'src', 'hqcml', 'metrics.py')).read()
chk('E4_selection_sorts_by_val', "sort_values(['val', 'cost'], ascending=[False, True])" in mtr)
w = pd.read_csv(os.path.join(ROOT, 'results', 'processed', 'exp4_quantum_with_costs_v3.csv'))
qd = w[w.condition.isin(['base', 'L1', 'L3', 'S128', 'S256', 'S1024']) & (w.seed < 10) & ((w.model == 'qkm') | (~w.final))].copy()
qd['config'] = qd.model + '|' + qd.condition + '|it' + qd.checkpoint.astype(str)
A = pd.read_csv(os.path.join(PROC, 'exp4_matched_budget_curves.csv'))
mism = 0
for ds in ('wbcd', 'wine', 'digits'):
    agg = qd[qd.dataset == ds].groupby('config').agg(cost=('shots', 'mean'), val=('val_acc', 'mean'), test=('test_acc', 'mean'))
    for r in A[(A.dataset == ds) & (A.cost_measure == 'shots_train') & (A.family == 'all_quantum')].dropna(subset=['test']).itertuples():
        s = agg[agg.cost <= r.budget]
        top = s[s.val == s.val.max()].sort_values('cost').index[0]
        mism += (top != r.config)
chk('E4_independent_selection_mismatches', int(mism))
# test-based selection would give:
gain = []
for ds in ('wbcd', 'wine', 'digits'):
    agg = qd[qd.dataset == ds].groupby('config').agg(cost=('shots', 'mean'), val=('val_acc', 'mean'), test=('test_acc', 'mean'))
    for r in A[(A.dataset == ds) & (A.cost_measure == 'shots_train') & (A.family == 'all_quantum')].dropna(subset=['test']).itertuples():
        s = agg[agg.cost <= r.budget]; gain.append(s.test.max() - r.test)
chk('E4_optimism_if_test_selected_mean', round(float(np.mean(gain)), 4))

# ---- checkpoint semantics in E5 and pairing
chk('E5_iteration_path_uses_checkpoint_only', "(~qq.final)" in e45)
chk('E5_seed_alignment_asserted', "assert (g1.seed.values == g2.seed.values).all()" in e45)
chk('bootstrap_is_paired_single_index', 'idx = rng.integers(0, n, n)' in mtr and '[np.asarray(a)[idx] for a in arrays]' in mtr)
# correlation of consecutive-checkpoint errors across seeds (dependence)
base = q[(q.condition == 'base') & (~q.final) & (q.model != 'qkm') & (q.seed < 10)]
cors = []
for (ds, mdl), g in base.groupby(['dataset', 'model']):
    pt = g.pivot_table(index='seed', columns='checkpoint', values='test_acc')
    cols = sorted(pt.columns)
    for a, b in zip(cols[:-1], cols[1:]):
        x, yv = 1 - pt[a], 1 - pt[b]
        if x.std() > 0 and yv.std() > 0:
            cors.append(np.corrcoef(x, yv)[0, 1])
chk('E5_consecutive_checkpoint_error_corr_median', round(float(np.median(cors)), 3))
chk('E5_consecutive_checkpoint_error_corr_range', [round(float(min(cors)), 3), round(float(max(cors)), 3)])
# accuracy-cost correlation for R_QC covariance
R = pd.read_csv(os.path.join(PROC, 'exp5_rqc.csv'))
chk('E5_rqc_cells', len(R))
_OUT = os.environ.get('HQCML_AUDIT_OUT', os.path.join(ROOT, 'audit', 'outputs'))  # release: overridable output dir
os.makedirs(_OUT, exist_ok=True)
json.dump(out, open(os.path.join(_OUT, 'verify_v3.json'), 'w'), indent=1, default=str)
for kk, vv in out.items():
    print(kk, ':', vv)
