"""Stage 10: (1) re-execute a sample of every experiment and compare with the stored raw rows;
(2) recompute the headline numbers directly from RAW files and compare with processed tables;
(3) verify every figure's source files exist. Writes reports/audit_report.json."""
import os, sys, json, hashlib, subprocess
import numpy as np, pandas as pd
ROOT = os.path.join(os.path.dirname(__file__), '..')
sys.path.insert(0, os.path.join(ROOT, 'src')); sys.path.insert(0, os.path.dirname(__file__))
RAW = os.path.join(ROOT, 'results', 'raw'); PROC = os.path.join(ROOT, 'results', 'processed')
rep = {'reexecution': {}, 'recompute': {}, 'figures': {}}

# ---------- 1. re-execution ----------
import exp1_validation as e1
cnt = pd.read_csv(os.path.join(RAW, 'exp1_counts.csv')); tim = pd.read_csv(os.path.join(RAW, 'exp1_times.csv'))
pts = [('ps', 25, 16, 16, 2, 512), ('spsa', 50, 12, 8, 4, 128), ('cobyla', 10, 16, 32, 1, 1024), ('cobyla', 50, 4, 8, 1, 256)]
ok = True
for p in pts:
    c, t, _ = e1.run_point(p)
    old = cnt[(cnt.workflow == p[0]) & (cnt.I == p[1]) & (cnt.P == p[2]) & (cnt.B == p[3]) & (cnt.M == p[4]) & (cnt.S == p[5])].iloc[0]
    ok &= (c['circ_counted'] == old.circ_counted) and (c['I_executed'] == old.I_executed)
    told = tim[(tim.workflow == p[0]) & (tim.I == p[1]) & (tim.P == p[2]) & (tim.B == p[3]) & (tim.M == p[4]) & (tim.S == p[5])]
    tnew = pd.DataFrame(t)
    ok &= np.allclose(np.sort(tnew.T_des.values), np.sort(told.T_des.values), rtol=1e-12)
rep['reexecution']['exp1_sample_identical'] = bool(ok)

import exp2_systems as e2
d2 = pd.read_csv(os.path.join(RAW, 'exp2_des.csv'))
k = d2[d2.key_comparison].head(40)
ok2 = all(np.isclose(e2.run((r.workflow, r.strategy, int(r.b), r.latency, int(r.workers), r.queue, int(r.seed)))['T_des'], r.T_des, rtol=1e-12)
          for r in k.itertuples())
rep['reexecution']['exp2_key_rows_identical'] = bool(ok2)

import exp3_ml as e3
q = pd.read_json(os.path.join(RAW, 'exp3_quantum_v2.jsonl'), lines=True)  # v2 authoritative
ok3, diffs = True, []
for opt in ('ps', 'spsa', 'cobyla'):
    for seed in (0, 7):
        new = pd.DataFrame(e3.run_vqc('wbcd', opt, 'base', seed))
        old = q[(q.dataset == 'wbcd') & (q.model == 'vqc_' + opt) & (q.condition == 'base') & (q.seed == seed)]
        for col in ('val_acc', 'test_acc', 'circuits', 'shots'):
            same = np.allclose(new[col].values, old[col].values)
            ok3 &= same
            if not same: diffs.append((opt, seed, col))
for ds, seed in (('wine', 0), ('wbcd', 7), ('digits', 3)):
    new = e3.run_qkm(ds, 'base', seed)[0]
    old = q[(q.dataset == ds) & (q.model == 'qkm') & (q.condition == 'base') & (q.seed == seed)].iloc[0]
    ok3 &= bool(np.isclose(new['test_acc'], old.test_acc, rtol=0, atol=1e-12)) and (new['circuits'] == old.circuits)
c = pd.read_json(os.path.join(RAW, 'exp3_classical.jsonl'), lines=True)
new = pd.DataFrame(e3.run_classical('digits', 3, 4))
old = c[(c.dataset == 'digits') & (c.seed == 3) & (c.n == 4)]
ok3 &= np.allclose(new.sort_values(['features', 'model', 'cand']).test_acc.values,
                   old.sort_values(['features', 'model', 'cand']).test_acc.values)
rep['reexecution']['exp3_sample_identical'] = bool(ok3)
rep['reexecution']['exp3_diffs'] = diffs

# ---------- 2. recompute headline numbers from raw ----------
qf = q[q.final]
base = qf[qf.condition == 'base'].groupby(['dataset', 'model']).test_acc.agg(['mean', 'size'])
summ = pd.read_csv(os.path.join(PROC, 'exp3_quantum_summary.csv')).set_index(['dataset', 'model', 'condition'])
rep['recompute']['exp3_base_means_match'] = bool(all(np.isclose(base.loc[(d, m), 'mean'], summ.loc[(d, m, 'base'), 'test_mean'])
                                                     for d, m in base.index))
rep['recompute']['exp3_base_seed_counts'] = {f'{d}/{m}': int(n) for (d, m), n in base['size'].items()}
cnt['err'] = cnt.circ_counted - cnt.circ_eq8_aposteriori
rep['recompute']['exp1_eq8_aposteriori_max_abs_err'] = int(cnt.err.abs().max())
rep['recompute']['exp1_eq8_apriori_exact_ps_spsa_kernel'] = bool((cnt[cnt.workflow != 'cobyla'].circ_counted == cnt[cnt.workflow != 'cobyla'].circ_eq8_apriori).all())
tim['ape'] = (tim.T_des - tim.T_eq11_aposteriori).abs() / tim.T_des * 100
rep['recompute']['exp1_mape_by_tsub'] = tim.groupby('t_sub').ape.mean().round(3).to_dict()
rep['recompute']['exp1_eq11_underestimates_all_cells'] = bool(((tim.groupby(['workflow', 't_sub']).apply(lambda g: (g.T_des - g.T_eq11_aposteriori).mean())) > 0).all())
R = pd.read_csv(os.path.join(PROC, 'exp5_rqc.csv'))
rep['recompute']['rqc_cells'] = len(R); rep['recompute']['rqc_all_below_1'] = bool((R.R_QC < 1).all())
rep['recompute']['rqc_log10_min_max'] = [float(np.log10(R.R_QC).min()), float(np.log10(R.R_QC).max())]
P = pd.read_csv(os.path.join(PROC, 'exp5_psi.csv'))
excl0 = (P.boot_lo > 0) | (P.boot_hi < 0)
rep['recompute']['psi_pairs'] = len(P); rep['recompute']['psi_undefined'] = int(P.psi.isna().sum())
rep['recompute']['psi_reportable'] = int(P.reportable.sum())
rep['recompute']['psi_reportable_ci_excludes_0'] = int((P.reportable & excl0).sum())
rep['recompute']['psi_reportable_sigma_gt_abs'] = int((P.reportable & (P.sigma_eq17 > P.psi.abs())).sum())
w = pd.read_csv(os.path.join(PROC, 'exp4_quantum_with_costs.csv')) if os.path.exists(os.path.join(PROC, 'exp4_quantum_with_costs.csv')) else pd.read_csv(os.path.join(RAW, 'exp4_quantum_with_costs.csv'))
ps_min = w[(w.model == 'vqc_ps') & w.condition.isin(['base', 'L1', 'L3', 'S128', 'S256', 'S1024'])].shots.min()
rep['recompute']['exp4_min_ps_config_shots'] = int(ps_min)
E = pd.read_csv(os.path.join(PROC, 'exp3_factor_effects.csv'))
rep['recompute']['exp3_factor_tests'] = len(E)
rep['recompute']['exp3_factor_sig_wilcoxon_holm'] = int((E.w_p_holm < 0.05).sum())
rep['recompute']['exp3_factor_sig_t_holm'] = int((E.t_p_holm < 0.05).sum())
T4 = pd.read_csv(os.path.join(PROC, 'exp4_optimiser_tests_matched_shots.csv'))
rep['recompute']['exp4_tests'] = len(T4); rep['recompute']['exp4_sig_holm'] = int((T4.w_p_holm < 0.05).sum())
rep['recompute']['exp4_min_p_holm'] = float(T4.w_p_holm.min())
T3 = pd.read_csv(os.path.join(PROC, 'exp3_base_quantum_vs_classical_tests.csv'))
rep['recompute']['exp3_any_quantum_mean_above_valbest_classical'] = bool((T3[T3.classical_is_val_best].mean_diff > 0).any())

# ---------- 3. figure provenance ----------
for f in sorted(os.listdir(os.path.join(ROOT, 'figures'))):
    if f.endswith('.source.txt'):
        srcs = open(os.path.join(ROOT, 'figures', f)).read().split()
        rep['figures'][f.replace('.source.txt', '')] = all(os.path.exists(s) for s in srcs)

# raw file checksums
rep['raw_sha256'] = {f: hashlib.sha256(open(os.path.join(RAW, f), 'rb').read()).hexdigest()[:16]
                     for f in sorted(os.listdir(RAW)) if os.path.isfile(os.path.join(RAW, f))}
rep['scope'] = ('SAMPLE-BASED re-execution: E1 4 optimiser points (+their DES rows); E2 40 key-comparison rows; '
                'E3 6 VQC runs (3 optimisers x 2 seeds), 3 QKM runs (v2 stratified), 1 classical seed. '
                'E4/E5 are deterministic functions of E3 raw data and were re-run in full separately. '
                'This is NOT a complete independent reproduction.')
json.dump(rep, open(os.path.join(ROOT, 'reports', 'audit_report_v2.json'), 'w'), indent=1, default=str)
print(json.dumps(rep, indent=1, default=str))
