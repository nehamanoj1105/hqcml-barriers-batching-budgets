"""v4 (supersedes numbers_registry.py and numbers_registry_v3.py): single source of every number reported in the revised manuscript.
Each entry is computed from a results file and written to
  - manuscript macros:   manuscript/results_macros.tex (release layout)  (\\newcommand{\\N<id>}{value})
  - traceability table:  audit/traceability/results_traceability.csv
The manuscript uses only these macros for experimental numbers."""
import os, sys, json, math, csv
import numpy as np, pandas as pd
ROOT = os.path.join(os.path.dirname(__file__), '..')
RAW = os.path.join(ROOT, 'results', 'raw'); PROC = os.path.join(ROOT, 'results', 'processed')
sys.path.insert(0, os.path.join(ROOT, 'src'))
from hqcml.circuits import gate_counts
from hqcml.des import t_shot_from_gates
DEV = json.load(open(os.path.join(ROOT, 'configs', 'device.json')))
REG = []


def reg(key, value, fmt, source, how, section):
    s = fmt.format(value) if not isinstance(value, str) else value
    REG.append(dict(macro='\\N' + key, value=s, source=source, computation=how, manuscript_section=section))
    return value


rp = lambda f: os.path.join(RAW, f); pp = lambda f: os.path.join(PROC, f)
rel = lambda p: os.path.relpath(p, ROOT)

# ---------- device / t_shot
reg('TshotVQC', t_shot_from_gates(*gate_counts(4, 2, 0)[:2], DEV) * 1e6, '{:.2f}', 'configs/device.json', 't_reset+t_readout+20*t_1q+8*t_2q (n=4,L=2)', '5.3')
reg('TshotQKM', t_shot_from_gates(8, 8, DEV) * 1e6, '{:.2f}', 'configs/device.json', 't_reset+t_readout+8*t_1q+8*t_2q (compute-uncompute, n=4)', '5.3')

# ---------- E1 counts
c = pd.read_csv(rp('exp1_counts.csv'))
for wf in ('ps', 'spsa', 'kernel'):
    g = c[c.workflow == wf]
    reg(f'EoneExact{wf.capitalize()}', int((g.circ_counted == g.circ_eq8_apriori).sum()), '{:d}', rel(rp('exp1_counts.csv')), f'count of {wf} points with counted == Eq.(8)', '7.1')
    reg(f'EonePts{wf.capitalize()}', len(g), '{:d}', rel(rp('exp1_counts.csv')), f'number of {wf} points', '7.1')
cb = c[c.workflow == 'cobyla'].copy()
cb['rel'] = (cb.circ_counted - cb.circ_eq8_apriori) / cb.circ_eq8_apriori
reg('EoneCobExact', int((cb.rel == 0).sum()), '{:d}', rel(rp('exp1_counts.csv')), 'COBYLA points with counted == a priori Eq.(8)', '7.1')
reg('EoneCobPts', len(cb), '{:d}', rel(rp('exp1_counts.csv')), 'COBYLA points', '7.1')
reg('EoneCobMAPE', 100 * cb.rel.abs().mean(), '{:.1f}', rel(rp('exp1_counts.csv')), 'mean |counted-apriori|/apriori, %', '7.1')
reg('EoneCobMax', 100 * cb.rel.abs().max(), '{:.0f}', rel(rp('exp1_counts.csv')), 'max |rel error|, %', '7.1')
reg('EoneCobOver', int((cb.rel > 0).sum()), '{:d}', rel(rp('exp1_counts.csv')), 'points where COBYLA exceeded the a priori count', '7.1')
reg('EoneCobUnder', int((cb.rel < 0).sum()), '{:d}', rel(rp('exp1_counts.csv')), 'points where COBYLA ran fewer evaluations (early stop)', '7.1')
reg('EoneCobMinNfev', int(cb[(cb.I == 50) & (cb.P == 4)].I_executed.min()), '{:d}', rel(rp('exp1_counts.csv')), 'min nfev at I=50,P=4', '7.1')
reg('EoneCobPostExact', int((cb.circ_counted == cb.circ_eq8_aposteriori).sum()), '{:d}', rel(rp('exp1_counts.csv')), 'COBYLA points exact with executed nfev', '7.1')

# ---------- E1 time
t = pd.read_csv(rp('exp1_times.csv'))
t['ape'] = 100 * (t.T_des - t.T_eq11_aposteriori).abs() / t.T_des
for ts, k in [(0.01, 'Ten'), (0.05, 'Fifty'), (0.1, 'Hundred'), (0.5, 'FiveHundred')]:
    reg(f'EoneMAPE{k}', t[t.t_sub == ts].ape.mean(), '{:.1f}', rel(rp('exp1_times.csv')), f'MAPE of Eq.(11) vs DES at t_sub={ts}s, all workflows', '7.1')
reg('EoneDESruns', len(t), '{:,d}', rel(rp('exp1_times.csv')), 'number of DES runs in E1b', '7.1')
under = (t.groupby(['workflow', 't_sub']).apply(lambda g: (g.T_des - g.T_eq11_aposteriori).mean()) > 0).all()
reg('EoneUnderAll', 'all' if under else 'NOT all', '{}', rel(rp('exp1_times.csv')), 'Eq.(11) mean below DES in every workflow x t_sub cell', '7.1')
ab = pd.read_csv(pp('exp1_ablation_summary.csv'))
nl = ab[ab.variant == 'no_load']
reg('EoneNoLoadMin', nl.MAPE_pct.min(), '{:.1f}', rel(pp('exp1_ablation_summary.csv')), 'min MAPE without load time', '7.1')
reg('EoneNoLoadMax', nl.MAPE_pct.max(), '{:.1f}', rel(pp('exp1_ablation_summary.csv')), 'max MAPE without load time', '7.1')
reg('EoneNoLoadBias', nl.bias_pct.abs().max(), '{:.1f}', rel(pp('exp1_ablation_summary.csv')), 'max |bias| without load time, %', '7.1')
cc_ = c[c.workflow != 'kernel'][['workflow', 'I', 'P', 'B', 'M', 'S', 'circ_counted']]
tt_ = t[t.workflow != 'kernel'].merge(cc_, on=['workflow', 'I', 'P', 'B', 'M', 'S'])
tt_['share'] = tt_.circ_counted * DEV['t_load_per_circuit'] / (tt_.T_des - tt_.T_eq11_aposteriori)
reg('EoneLoadShare', 100 * tt_.share.median(), '{:.0f}', rel(rp('exp1_times.csv')) + '; ' + rel(rp('exp1_counts.csv')), 'median over E1 VQC DES runs of (counted circuits * t_load) / (T_DES - T_Eq11)', '7.1')
ext = pd.read_csv(pp('model_ext_A_full_grid.csv'))
reg('ExtAMin', ext.MAPE_extended.min(), '{:.2f}', rel(pp('model_ext_A_full_grid.csv')), 'min MAPE of Eq.(tbatchext) over workflow x t_sub', '7.1')
reg('ExtAMax', ext.MAPE_extended.max(), '{:.1f}', rel(pp('model_ext_A_full_grid.csv')), 'max MAPE of Eq.(tbatchext)', '7.1')
reg('ExtABias', ext.bias.abs().max(), '{:.1f}', rel(pp('model_ext_A_full_grid.csv')), 'max |mean bias| of Eq.(tbatchext), %', '7.1')
reg('ExtAMaxAPE', ext.max_APE.max(), '{:.0f}', rel(pp('model_ext_A_full_grid.csv')), 'max single-run APE of Eq.(tbatchext), %', '7.1')
e9 = pd.read_csv(pp('exp1_eq9_error.csv'))
reg('EqNineTenMin', e9[e9.t_sub == 0.01].MAPE_pct.min(), '{:.1f}', rel(pp('exp1_eq9_error.csv')), 'Eq.(9) b=1 MAPE at 10 ms, min over workflows', '7.1')
reg('EqNineTenMax', e9[e9.t_sub == 0.01].MAPE_pct.max(), '{:.1f}', rel(pp('exp1_eq9_error.csv')), 'Eq.(9) b=1 MAPE at 10 ms, max', '7.1')
reg('EqNineRestMax', e9[e9.t_sub >= 0.05].MAPE_pct.max(), '{:.1f}', rel(pp('exp1_eq9_error.csv')), 'Eq.(9) b=1 max MAPE at >=50 ms', '7.1')
B = pd.read_csv(pp('model_ext_B_async.csv'))
reg('ExtBMinTen', B[B.latency == 0.01].MAPE.min(), '{:.1f}', rel(pp('model_ext_B_async.csv')), 'Eq.(tasync) MAPE at 10 ms, min over workflows', '7.1')
reg('ExtBMaxTen', B[B.latency == 0.01].MAPE.max(), '{:.1f}', rel(pp('model_ext_B_async.csv')), 'Eq.(tasync) MAPE at 10 ms, max', '7.1')
reg('ExtBMax', B.MAPE.max(), '{:.1f}', rel(pp('model_ext_B_async.csv')), 'Eq.(tasync) max MAPE (1 s latency)', '7.1')
reg('ExtBMinBias', B.mean_bias.min(), '{:.2f}', rel(pp('model_ext_B_async.csv')), 'smallest mean bias of Eq.(tasync), % (positive = underestimate)', '7.1')

# ---------- E2
sp = pd.read_csv(pp('exp2_batching_speedup_q0.csv'))
reg('EtwoBatchTenMin', sp[sp.latency == 0.01]['16'].min(), '{:.1f}', rel(pp('exp2_batching_speedup_q0.csv')), 'speed-up b=16 vs b=1, 10 ms, min over workflows', '7.2')
reg('EtwoBatchTenMax', sp[sp.latency == 0.01]['16'].max(), '{:.1f}', rel(pp('exp2_batching_speedup_q0.csv')), 'max', '7.2')
reg('EtwoBatchOneSMin', sp[sp.latency == 1.0]['16'].min(), '{:.1f}', rel(pp('exp2_batching_speedup_q0.csv')), 'speed-up b=16, 1 s, min', '7.2')
reg('EtwoBatchOneSMax', sp[sp.latency == 1.0]['16'].max(), '{:.1f}', rel(pp('exp2_batching_speedup_q0.csv')), 'speed-up b=16, 1 s, max', '7.2')
reg('EtwoBatchPSsixtyfour', sp[(sp.latency == 1.0) & (sp.workflow == 'ps')]['64'].iloc[0], '{:.0f}', rel(pp('exp2_batching_speedup_q0.csv')), 'PS b=64, 1 s', '7.2')
reg('EtwoBatchQKMsixtyfour', sp[(sp.latency == 1.0) & (sp.workflow == 'kernel')]['64'].iloc[0], '{:.0f}', rel(pp('exp2_batching_speedup_q0.csv')), 'QKM b=64, 1 s', '7.2')
reg('EtwoBatchSPSAcap', sp[(sp.latency == 1.0) & (sp.workflow == 'spsa')]['32'].iloc[0], '{:.1f}', rel(pp('exp2_batching_speedup_q0.csv')), 'SPSA b=32 (= b=64), 1 s', '7.2')
sh = pd.read_csv(pp('exp2_overhead_share.csv'))
ind = sh[sh.strategy == 'individual']
reg('EtwoOvhIndMin', 100 * ind.overhead_share.min(), '{:.0f}', rel(pp('exp2_overhead_share.csv')), 'latency+queue share, individual, min', '7.2')
reg('EtwoOvhIndMax', 100 * ind.overhead_share.max(), '{:.1f}', rel(pp('exp2_overhead_share.csv')), 'max', '7.2')
bt = sh[sh.strategy == 'batched']
reg('EtwoOvhBTenMin', 100 * bt[bt.latency == 0.01].overhead_share.min(), '{:.0f}', rel(pp('exp2_overhead_share.csv')), 'b=16 share at 10 ms min', '7.2')
reg('EtwoOvhBTenMax', 100 * bt[bt.latency == 0.01].overhead_share.max(), '{:.0f}', rel(pp('exp2_overhead_share.csv')), 'b=16 share at 10 ms max', '7.2')
reg('EtwoOvhBOneMin', 100 * bt[bt.latency == 1.0].overhead_share.min(), '{:.0f}', rel(pp('exp2_overhead_share.csv')), 'b=16 share at 1 s min', '7.2')
reg('EtwoOvhBOneMax', 100 * bt[bt.latency == 1.0].overhead_share.max(), '{:.0f}', rel(pp('exp2_overhead_share.csv')), 'b=16 share at 1 s max', '7.2')
ws = pd.read_csv(pp('exp2_worker_speedup_q0.csv'))
w16 = ws[ws.b == 16]
for wf, k in [('kernel', 'QKM'), ('ps', 'PS'), ('spsa', 'SPSA')]:
    reg(f'EtwoW{k}Ten', w16[(w16.workflow == wf) & np.isclose(w16.latency, 0.01)]['8'].iloc[0], '{:.1f}', rel(pp('exp2_worker_speedup_q0.csv')), f'{wf} 8 workers vs 1, b=16, 10 ms', '7.2')
    reg(f'EtwoW{k}One', w16[(w16.workflow == wf) & np.isclose(w16.latency, 1.0)]['8'].iloc[0], '{:.2f}', rel(pp('exp2_worker_speedup_q0.csv')), f'{wf} 8 workers, b=16, 1 s', '7.2')
reg('EtwoWSPSAmax', w16[w16.workflow == 'spsa'][['2', '4', '8']].max().max(), '{:.2f}', rel(pp('exp2_worker_speedup_q0.csv')), 'max SPSA worker speed-up, b=16', '7.2')
se = pd.read_csv(pp('exp2_session_effect_b16.csv'))
s1 = se[(np.isclose(se.latency, 0.1)) & (np.isclose(se['queue'], 1.0))]
reg('EtwoSessMin', s1.session_speedup.min(), '{:.1f}', rel(pp('exp2_session_effect_b16.csv')), 'session vs batched, b=16, 100 ms, q=1 s, min', '7.2')
reg('EtwoSessMax', s1.session_speedup.max(), '{:.1f}', rel(pp('exp2_session_effect_b16.csv')), 'max', '7.2')
ks = pd.read_csv(pp('exp2_key_comparison_summary_v2.csv')).set_index(['workflow', 'strategy'])
for wf, kw in [('ps', 'PS'), ('spsa', 'SPSA'), ('kernel', 'QKM')]:
    for st, kst in [('individual', 'Ind'), ('batched', 'Bat'), ('session', 'Ses'), ('parallel', 'Par'), ('parallel_session', 'ParSes')]:
        r = ks.loc[(wf, st)]
        reg(f'Key{kw}{kst}', r.mean_s, '{:,.1f}' if r.mean_s < 100 else '{:,.0f}', rel(pp('exp2_key_comparison_summary_v2.csv')), f'mean modelled time, {wf} {st}, 20 seeds', '7.2')
        reg(f'Key{kw}{kst}CI', f'{r.ci_lo:,.1f}--{r.ci_hi:,.1f}' if r.mean_s < 100 else f'{r.ci_lo:,.0f}--{r.ci_hi:,.0f}', '{}', rel(pp('exp2_key_comparison_summary_v2.csv')), f'95% CI, {wf} {st}', '7.2')
kt = pd.read_csv(pp('exp2_key_comparison_tests_paired_v2.csv'))
reg('KeyTests', len(kt), '{:d}', rel(pp('exp2_key_comparison_tests_paired_v2.csv')), 'number of paired tests', '7.2')
reg('KeySig', int((kt.wilcoxon_p_holm < 0.05).sum()), '{:d}', rel(pp('exp2_key_comparison_tests_paired_v2.csv')), 'Holm-significant (Wilcoxon)', '7.2')
reg('KeyPmaxSig', kt[kt.wilcoxon_p_holm < 0.05].wilcoxon_p_holm.max(), '{:.1e}', rel(pp('exp2_key_comparison_tests_paired_v2.csv')), 'largest Holm-adjusted p among significant', '7.2')
ns = kt[kt.wilcoxon_p_holm >= 0.05].iloc[0]
reg('KeyNSp', ns.wilcoxon_p_holm, '{:.2f}', rel(pp('exp2_key_comparison_tests_paired_v2.csv')), f'non-significant test: {ns.workflow} {ns.A} vs {ns.B}', '7.2')
reg('KeyNSttest', ns.paired_t_log_p_holm, '{:.2f}', rel(pp('exp2_key_comparison_tests_paired_v2.csv')), 'paired t (log) Holm p, same test', '7.2')
old = pd.read_csv(os.path.join(ROOT, 'results', 'historical', 'processed_v1_original', 'exp2_key_comparison_tests.csv'))
reg('KeyOldMWU', len(old), '{:d}', 'results/historical/processed_v1_original/exp2_key_comparison_tests.csv', 'v1 Mann-Whitney tests (superseded)', 'audit')

# ---------- E3
qs = pd.read_csv(pp('exp3_quantum_summary.csv')).set_index(['dataset', 'model', 'condition'])
cs = pd.read_csv(pp('exp3_classical_summary.csv'))
DS = {'wbcd': 'W', 'wine': 'Wi', 'digits': 'D'}
for ds, kd in DS.items():
    for m, km in [('qkm', 'QKM'), ('vqc_ps', 'PS'), ('vqc_spsa', 'SPSA'), ('vqc_cobyla', 'COB')]:
        r = qs.loc[(ds, m, 'base')]
        reg(f'Acc{km}{kd}', r.test_mean, '{:.3f}', rel(pp('exp3_quantum_summary.csv')), f'mean test acc {m} {ds} base, 20 seeds', '7.3')
        reg(f'Acc{km}{kd}CI', f'{r.ci_lo:.3f}--{r.ci_hi:.3f}', '{}', rel(pp('exp3_quantum_summary.csv')), '95% CI', '7.3')
    for feat in ('pca', 'full'):
        for cm, kc in [('logreg', 'LR'), ('svm_rbf', 'SVM'), ('rf', 'RF'), ('gb', 'GB')]:
            r = cs[(cs.dataset == ds) & (cs.features == feat) & (cs.n == 4) & (cs.model == cm)].iloc[0]
            reg(f'Acc{kc}{"P" if feat == "pca" else "F"}{kd}', r.test_mean, '{:.3f}', rel(pp('exp3_classical_summary.csv')), f'{cm} {feat} {ds}', '7.3')
T3 = pd.read_csv(pp('exp3_base_quantum_vs_classical_tests.csv'))
vb = T3[T3.classical_is_val_best]
reg('VQCvsSVMpmax', vb[vb.quantum != 'qkm'].w_p_holm_primary.max(), '{:.3f}', rel(pp('exp3_base_quantum_vs_classical_tests.csv')), 'max Holm p, VQC vs val-best classical (RBF-SVM)', '7.3')
reg('VQCvsSVMrmin', vb[vb.quantum != 'qkm'].r_rb.abs().min(), '{:.2f}', rel(pp('exp3_base_quantum_vs_classical_tests.csv')), 'min |r_rb|', '7.3')
for ds, kd in DS.items():
    r = vb[(vb.quantum == 'qkm') & (vb.dataset == ds)].iloc[0]
    reg(f'QKMdiff{kd}', r.mean_diff, '{:+.3f}', rel(pp('exp3_base_quantum_vs_classical_tests.csv')), f'QKM - RBF-SVM (PCA-4) {ds}', '7.3')
    reg(f'QKMp{kd}', r.w_p_holm_primary, '{:.3f}', rel(pp('exp3_base_quantum_vs_classical_tests.csv')), f'v4 primary-family (12) Holm Wilcoxon p, QKM vs SVM {ds}', '7.3')
    reg(f'QKMt{kd}', r.t_p_holm_primary, '{:.3f}', rel(pp('exp3_base_quantum_vs_classical_tests.csv')), f'v4 primary-family Holm paired-t p {ds}', '7.3')
    reg(f'QKMpSec{kd}', r.w_p_holm, '{:.3f}', rel(pp('exp3_base_quantum_vs_classical_tests.csv')), f'Holm p in the 48-test family (v3 definition) {ds}', '7.3')
    reg(f'QKMpRaw{kd}', r.w_p, '{:.3f}', rel(pp('exp3_base_quantum_vs_classical_tests.csv')), f'uncorrected Wilcoxon p {ds}', '7.3')
    reg(f'QKMdz{kd}', r.dz, '{:.2f}', rel(pp('exp3_base_quantum_vs_classical_tests.csv')), f'd_z {ds}', '7.3')
reg('ETthreePrimary', int(T3.classical_is_val_best.sum()), '{:d}', rel(pp('exp3_base_quantum_vs_classical_tests.csv')), 'primary family size', '7.3')
reg('PrimSig', int((vb.w_p_holm_primary < 0.05).sum()), '{:d}', rel(pp('exp3_base_quantum_vs_classical_tests.csv')), 'primary-family significant (of 12)', '7.3')
reg('ETthreeTests', len(T3), '{:d}', rel(pp('exp3_base_quantum_vs_classical_tests.csv')), 'tests in family', '7.3')
v1 = pd.read_csv(os.path.join(ROOT, 'results', 'historical', 'processed_v1_original', 'exp3_base_quantum_vs_classical_tests.csv'))
v1q = v1[(v1.quantum == 'qkm') & v1.classical_is_val_best].set_index('dataset')
v1s = pd.read_csv(os.path.join(ROOT, 'results', 'historical', 'processed_v1_original', 'exp3_quantum_summary.csv')).set_index(['dataset', 'model', 'condition'])
for ds, kd in DS.items():
    reg(f'OldQKM{kd}', v1s.loc[(ds, 'qkm', 'base')].test_mean, '{:.3f}', 'results/historical/processed_v1_original/exp3_quantum_summary.csv', f'v1 (non-stratified) QKM {ds}', 'corrections')
    reg(f'OldQKMp{kd}', v1q.loc[ds].w_p_holm, '{:.3f}', 'results/historical/processed_v1_original/exp3_base_quantum_vs_classical_tests.csv', f'v1 Holm p {ds}', 'corrections')
E = pd.read_csv(pp('exp3_factor_effects.csv'))
reg('FacTests', len(E), '{:d}', rel(pp('exp3_factor_effects.csv')), 'factor contrasts', '7.3')
reg('FacSigW', int((E.w_p_holm < 0.05).sum()), '{:d}', rel(pp('exp3_factor_effects.csv')), 'Holm-significant Wilcoxon', '7.3')
reg('FacSigT', int((E.t_p_holm < 0.05).sum()), '{:d}', rel(pp('exp3_factor_effects.csv')), 'Holm-significant paired t', '7.3')
sig = E[E.t_p_holm < 0.05]
reg('FacSigDepth', int((sig.condition == 'L1').sum()), '{:d}', rel(pp('exp3_factor_effects.csv')), 'of which depth L1', '7.3')
reg('FacSigWidth', int((sig.condition == 'q8_ro').sum()), '{:d}', rel(pp('exp3_factor_effects.csv')), 'of which width n=8', '7.3')
reg('FacDzMin', sig.dz.abs().min(), '{:.1f}', rel(pp('exp3_factor_effects.csv')), 'min |dz| among significant', '7.3')
reg('FacDzMax', sig.dz.abs().max(), '{:.1f}', rel(pp('exp3_factor_effects.csv')), 'max |dz|', '7.3')
qq = qs.reset_index()
vq = qq[qq.model != 'qkm']
reg('LoneMin', vq[vq.condition == 'L1'].test_mean.min(), '{:.2f}', rel(pp('exp3_quantum_summary.csv')), 'min VQC acc at L=1', '7.3')
reg('LoneMax', vq[vq.condition == 'L1'].test_mean.max(), '{:.2f}', rel(pp('exp3_quantum_summary.csv')), 'max VQC acc at L=1', '7.3')
g8 = vq[(vq.condition == 'q8_ro') & vq.model.isin(['vqc_spsa', 'vqc_cobyla'])]
reg('QeightMin', g8.test_mean.min(), '{:.2f}', rel(pp('exp3_quantum_summary.csv')), 'min SPSA/COBYLA acc at n=8', '7.3')
reg('QeightMax', g8.test_mean.max(), '{:.2f}', rel(pp('exp3_quantum_summary.csv')), 'max SPSA/COBYLA acc at n=8', '7.3')
p8 = vq[(vq.condition == 'q8_ro') & (vq.model == 'vqc_ps')]
reg('QeightPSMin', p8.test_mean.min(), '{:.2f}', rel(pp('exp3_quantum_summary.csv')), 'PS at n=8 min', '7.3')
reg('QeightPSMax', p8.test_mean.max(), '{:.2f}', rel(pp('exp3_quantum_summary.csv')), 'PS at n=8 max', '7.3')
# noise effect magnitude: max |mean change| vs base for p2 / r conditions over all models
nz = E[E.condition.str.startswith('p2_') | E.condition.str.startswith('r_')]
reg('NoiseMaxDiff', nz.mean_diff.abs().max(), '{:.3f}', rel(pp('exp3_factor_effects.csv')), 'max |mean change| vs base over p2 and r sweeps (all models, 10 seeds)', '7.3')
nzv = nz[nz.model != 'vqc_cobyla']
reg('NoiseMaxDiffNoCob', nzv.mean_diff.abs().max(), '{:.3f}', rel(pp('exp3_factor_effects.csv')), 'same excluding COBYLA', '7.3')
# evaluation (shot) noise between duplicate evaluations of identical parameters (PS/SPSA)
q = pd.read_json(rp('exp3_quantum_v3.jsonl'), lines=True)
d = q[q.model.isin(['vqc_ps', 'vqc_spsa'])]
pv = d.pivot_table(index=['dataset', 'model', 'condition', 'seed', 'checkpoint'], columns='final', values='test_acc').dropna()
reg('DupPairs', len(pv), '{:d}', rel(rp('exp3_quantum_v3.jsonl')), 'PS/SPSA (final, last checkpoint) pairs with identical parameters', 'audit')
reg('DupMeanAbs', (pv[True] - pv[False]).abs().mean(), '{:.3f}', rel(rp('exp3_quantum_v3.jsonl')), 'mean |test-acc difference| between two shot-sampled evaluations of identical parameters', 'audit')
reg('DupMaxAbs', (pv[True] - pv[False]).abs().max(), '{:.3f}', rel(rp('exp3_quantum_v3.jsonl')), 'max', 'audit')
allvqc = q[q.model != 'qkm']
dup = allvqc.groupby(['dataset', 'model', 'condition', 'seed', 'checkpoint']).size()
reg('DupGroups', int((dup > 1).sum()), '{:,d}', rel(rp('exp3_quantum_v3.jsonl')), 'groups where a final record shares its iteration with a checkpoint record', 'audit')
qk = q[q.model == 'qkm']
fr = (qk.n_pos_train_subsample / qk.N_train - qk.n_pos_train_full / qk.n_train_full).abs()
reg('StratMaxDev', fr.max(), '{:.4f}', rel(rp('exp3_quantum_v3.jsonl')), 'max |positive-class fraction subsample - full training split| (v2)', 'audit')

wq = pd.read_csv(pp('exp3_width_qkm_vs_classical_v2.csv'))
w8 = wq[wq.n == 8].set_index('dataset')
for ds, kd in DS.items():
    reg(f'WqkmEight{kd}', w8.loc[ds].qkm_mean, '{:.3f}', rel(pp('exp3_width_qkm_vs_classical_v2.csv')), f'QKM n=8 readout-only {ds}', '7.3')
    reg(f'WclsEight{kd}', w8.loc[ds].classical_mean, '{:.3f}', rel(pp('exp3_width_qkm_vs_classical_v2.csv')), f'val-best classical on 8 PCA features {ds}', '7.3')
reg('WqkmSig', int((wq.w_p_holm < 0.05).sum()), '{:d}', rel(pp('exp3_width_qkm_vs_classical_v2.csv')), 'Holm-significant differences (6 tests)', '7.3')
reg('WqkmAbove', int((wq.mean_diff > 0).sum()), '{:d}', rel(pp('exp3_width_qkm_vs_classical_v2.csv')), 'tests with QKM mean above classical', '7.3')
reg('WqkmMaxAbove', wq.mean_diff.max(), '{:.3f}', rel(pp('exp3_width_qkm_vs_classical_v2.csv')), 'largest QKM - classical difference', '7.3')

# ---------- E4
A = pd.read_csv(pp('exp4_matched_budget_curves.csv'))
g = A[(A.cost_measure == 'shots_train') & (A.family == 'all_quantum')].dropna(subset=['test'])
for ds, kd in DS.items():
    gg = g[g.dataset == ds]
    lo = gg[gg.budget <= 2.1e5].iloc[-1]; mid = gg[gg.budget <= 1.1e6].iloc[-1]; hi = gg.iloc[-1]
    reg(f'MBlo{kd}', lo.test, '{:.3f}', rel(pp('exp4_matched_budget_curves.csv')), f'A*(C0) at C0={lo.budget:.3g} shots, {ds}, config {lo.config}', '7.4')
    reg(f'MBloCfg{kd}', lo.config.split('|')[0].replace('vqc_', '').upper(), '{}', rel(pp('exp4_matched_budget_curves.csv')), 'selected family', '7.4')
    reg(f'MBmid{kd}', mid.test, '{:.3f}', rel(pp('exp4_matched_budget_curves.csv')), f'A*(C0) at C0={mid.budget:.3g}, {ds}, config {mid.config}', '7.4')
    reg(f'MBmidCfg{kd}', mid.config.split('|')[0].replace('vqc_', '').upper(), '{}', rel(pp('exp4_matched_budget_curves.csv')), 'selected family', '7.4')
    reg(f'MBhi{kd}', hi.test, '{:.3f}', rel(pp('exp4_matched_budget_curves.csv')), f'A*(C0) at largest budget {hi.budget:.3g}, {ds}, config {hi.config}', '7.4')
reg('MBloBudget', g[g.budget <= 2.1e5].budget.max(), '{:.2g}', rel(pp('exp4_matched_budget_curves.csv')), 'low budget grid value', '7.4')
reg('MBmidBudget', g[g.budget <= 1.1e6].budget.max(), '{:.2g}', rel(pp('exp4_matched_budget_curves.csv')), 'mid budget grid value', '7.4')
w = pd.read_csv(pp('exp4_quantum_with_costs_v3.csv'))
dd = w[(w.model == 'vqc_ps') & (~w.final) & w.condition.isin(['base', 'L1', 'L3', 'S128', 'S256', 'S1024'])]
reg('MBpsMin', dd.shots.min(), '{:,.0f}', rel(pp('exp4_quantum_with_costs_v3.csv')), 'cheapest PS configuration (5 iterations, S=128, L=2)', '7.4')
qkmin = w[(w.model == 'qkm') & w.condition.isin(['S128'])].groupby('dataset').shots.mean()
reg('MBqkmMinW', qkmin['wbcd'], '{:,.0f}', rel(pp('exp4_quantum_with_costs_v3.csv')), 'cheapest QKM config, WBCD (S=128, N=120)', '7.4')
T4 = pd.read_csv(pp('exp4_optimiser_tests_matched_shots.csv'))
reg('MBtests', len(T4), '{:d}', rel(pp('exp4_optimiser_tests_matched_shots.csv')), 'optimiser contrasts at matched shots', '7.4')
reg('MBsig', int((T4.w_p_holm < 0.05).sum()), '{:d}', rel(pp('exp4_optimiser_tests_matched_shots.csv')), 'Holm-significant', '7.4')
reg('MBpmin', T4.w_p_holm.min(), '{:.3f}', rel(pp('exp4_optimiser_tests_matched_shots.csv')), 'smallest Holm p', '7.4')
cl = A[(A.cost_measure == 'host_fit_s_measured')].dropna(subset=['test'])
reg('MBclassMin', cl.groupby('dataset').test.max().min(), '{:.3f}', rel(pp('exp4_matched_budget_curves.csv')), 'classical best A* over host-time budgets, min over datasets', '7.4')
reg('MBclassMax', cl.groupby('dataset').test.max().max(), '{:.3f}', rel(pp('exp4_matched_budget_curves.csv')), 'max over datasets', '7.4')
reg('MBclassTime', 1000 * cl.budget.max(), '{:.0f}', rel(pp('exp4_matched_budget_curves.csv')), 'largest classical host-time budget in curve, ms', '7.4')
# inference accounting for QKM (v2 instrumented)
qb = qk[qk.condition == 'base']
reg('QKMinfRatioW', ((qb[qb.dataset == 'wbcd'].val_inference_circuits + qb[qb.dataset == 'wbcd'].test_inference_circuits) / qb[qb.dataset == 'wbcd'].circuits).mean(), '{:.1f}', rel(rp('exp3_quantum_v3.jsonl')), 'QKM (validation+test inference circuits) / training circuits, WBCD', '7.4')

# ---------- E5
Rq = pd.read_csv(pp('exp5_rqc.csv'))
inc = json.load(open(pp('exp5_rqc_incremental_value.json')))
reg('RQCcells', len(Rq), '{:d}', rel(pp('exp5_rqc.csv')), 'cells', '7.5')
reg('RQCbelow', 'all' if (Rq.R_QC < 1).all() else 'not all', '{}', rel(pp('exp5_rqc.csv')), 'all R_QC < 1', '7.5')
reg('RQClogMin', np.log10(Rq.R_QC).min(), '{:.1f}', rel(pp('exp5_rqc.csv')), 'min log10 R', '7.5')
reg('RQClogMax', np.log10(Rq.R_QC).max(), '{:.1f}', rel(pp('exp5_rqc.csv')), 'max log10 R', '7.5')
reg('RQCrange', inc['log10R_range'], '{:.1f}', rel(pp('exp5_rqc_incremental_value.json')), 'decades spanned', '7.5')
reg('RQCvar', inc['var_logR'], '{:.2f}', rel(pp('exp5_rqc_incremental_value.json')), 'var ln R', '7.5')
reg('RQCvarCost', inc['var_log_cost_ratio'], '{:.2f}', rel(pp('exp5_rqc_incremental_value.json')), 'var ln cost ratio', '7.5')
reg('RQCvarAcc', inc['var_log_acc_ratio'], '{:.3f}', rel(pp('exp5_rqc_incremental_value.json')), 'var ln accuracy ratio', '7.5')
reg('RQCcorr', inc['corr_logR_logcost'], '{:.4f}', rel(pp('exp5_rqc_incremental_value.json')), 'corr(ln R, ln cost ratio)', '7.5')
reg('RQCtauAcc', inc['mean_tau_R_vs_accuracy'], '{:.2f}', rel(pp('exp5_rqc_incremental_value.json')), 'mean Kendall tau, R vs accuracy', '7.5')
reg('RQCtauCost', inc['mean_tau_R_vs_neg_cost'], '{:.2f}', rel(pp('exp5_rqc_incremental_value.json')), 'mean Kendall tau, R vs -cost', '7.5')
reg('RQCbestDiff', 100 * inc['frac_best_differs'], '{:.0f}', rel(pp('exp5_rqc_incremental_value.json')), '% of rankings where R-best != most accurate', '7.5')
K = pd.read_csv(pp('exp5_rqc_ranking.csv'))
reg('RQCrankings', len(K), '{:d}', rel(pp('exp5_rqc_ranking.csv')), 'number of rankings compared', '7.5')
reg('RQCsigMin', Rq.sigma_lnR_eq15.min(), '{:.2f}', rel(pp('exp5_rqc.csv')), 'min sigma ln R (Eq. 15)', '7.5')
reg('RQCsigMax', Rq.sigma_lnR_eq15.max(), '{:.2f}', rel(pp('exp5_rqc.csv')), 'max sigma ln R', '7.5')
Rq['boot_half'] = (Rq.boot_lnR_hi - Rq.boot_lnR_lo) / 2
reg('RQCbootRatio', (Rq.boot_half / (1.96 * Rq.sigma_lnR_eq15)).median(), '{:.2f}', rel(pp('exp5_rqc.csv')), 'median ratio of bootstrap half-width to 1.96*sigma_Eq15', '7.5')
spread = Rq.groupby(['dataset', 'quantum', 'classical', 'c_cost']).log10_R.agg(lambda s: s.max() - s.min())
reg('RQCdefSpreadMin', spread.min(), '{:.1f}', rel(pp('exp5_rqc.csv')), 'min spread of log10 R across the 5 quantum cost definitions (fixed pair)', '7.5')
reg('RQCdefSpreadMax', spread.max(), '{:.1f}', rel(pp('exp5_rqc.csv')), 'max spread', '7.5')
P = pd.read_csv(pp('exp5_psi.csv'))
ex = (P.boot_lo > 0) | (P.boot_hi < 0)
reg('PsiPairs', len(P), '{:d}', rel(pp('exp5_psi.csv')), 'pairs', '7.5')
reg('PsiUndef', int(P.psi.isna().sum()), '{:d}', rel(pp('exp5_psi.csv')), 'undefined (cost unchanged)', '7.5')
reg('PsiRep', int(P.reportable.sum()), '{:d}', rel(pp('exp5_psi.csv')), 'meet conditions (a)-(c)', '7.5')
reg('PsiRepCI', int((P.reportable & ex).sum()), '{:d}', rel(pp('exp5_psi.csv')), 'reportable and bootstrap CI excludes 0', '7.5')
reg('PsiRepSig', int((P.reportable & (P.sigma_eq17 > P.psi.abs())).sum()), '{:d}', rel(pp('exp5_psi.csv')), 'reportable with sigma_Eq17 > |psi|', '7.5')
reg('PsiResolved', int((P.reportable & (P.psi.abs() > 2 * P.sigma_eq17)).sum()), '{:d}', rel(pp('exp5_psi.csv')), 'reportable with |psi| > 2 sigma', '7.5')
rp_ = P[P.reportable]
signs = rp_.groupby(['dataset', 'model', 'path']).psi.agg(lambda s: (s > 0).any() and (s < 0).any())
reg('PsiSignFlip', int(signs.sum()), '{:d}', rel(pp('exp5_psi.csv')), 'paths (dataset x model x path) with both signs among reportable pairs', '7.5')
reg('PsiPaths', len(signs), '{:d}', rel(pp('exp5_psi.csv')), 'paths considered', '7.5')
cw = P[(P.dataset == 'wbcd') & (P.model == 'vqc_cobyla')]
reg('PsiCobDepth', cw[cw.path == 'depth_L'].psi.dropna().iloc[0], '{:.2f}', rel(pp('exp5_psi.csv')), 'WBCD COBYLA depth L1->L2', '7.5')
reg('PsiCobShotMin', cw[cw.path == 'shots_S'].psi.min(), '{:.2f}', rel(pp('exp5_psi.csv')), 'WBCD COBYLA shots path min', '7.5')
reg('PsiCobShotMax', cw[cw.path == 'shots_S'].psi.max(), '{:.2f}', rel(pp('exp5_psi.csv')), 'WBCD COBYLA shots path max', '7.5')
P1 = pd.read_csv(os.path.join(ROOT, 'results', 'historical', 'processed_v1_original', 'exp5_psi.csv'))
ex1 = (P1.boot_lo > 0) | (P1.boot_hi < 0)
reg('OldPsiRepCI', int((P1.reportable & ex1).sum()), '{:d}', 'results/historical/processed_v1_original/exp5_psi.csv', 'v1 value (duplicate-checkpoint bug)', 'corrections')
reg('OldPsiRepSig', int((P1.reportable & (P1.sigma_eq17 > P1.psi.abs())).sum()), '{:d}', 'results/historical/processed_v1_original/exp5_psi.csv', 'v1 value', 'corrections')
inc1 = json.load(open(os.path.join(ROOT, 'results', 'historical', 'processed_v1_original', 'exp5_rqc_incremental_value.json')))
reg('OldRQCvar', inc1['var_logR'], '{:.2f}', 'results/historical/processed_v1_original/exp5_rqc_incremental_value.json', 'v1 var ln R', 'corrections')


# ======================= v3 additions =======================
# CI method
qs3 = pd.read_csv(pp('exp3_quantum_summary.csv')); cs3 = pd.read_csv(pp('exp3_classical_summary.csv'))
reg('CIoldAbove', int((pd.read_csv(os.path.join(ROOT, 'results', 'historical', 'processed_v2_frozen', 'exp3_quantum_summary.csv')).ci_hi > 1).sum() + (pd.read_csv(os.path.join(ROOT, 'results', 'historical', 'processed_v2_frozen', 'exp3_classical_summary.csv')).ci_hi > 1).sum()), '{:d}', 'results/historical/processed_v2_frozen/exp3_*_summary.csv', 'v2 t-intervals with upper limit > 1', 'stats')
reg('CInewAbove', int((qs3.ci_hi > 1).sum() + (cs3.ci_hi > 1).sum()), '{:d}', rel(pp('exp3_quantum_summary.csv')), 'v3 bootstrap intervals with upper limit > 1', 'stats')
w_ = cs3[(cs3.dataset == 'wine') & (cs3.features == 'full') & (cs3.n == 4) & (cs3.model == 'svm_rbf')].iloc[0]
reg('WineSVMci', f'{w_.ci_lo:.3f}--{w_.ci_hi:.3f}', '{}', rel(pp('exp3_classical_summary.csv')), 'Wine RBF-SVM all features, bootstrap CI', '7.3')
reg('WineSVMtci', f'{w_.tci_lo:.3f}--{w_.tci_hi:.3f}', '{}', rel(pp('exp3_classical_summary.csv')), 'same, v2 t-interval', '7.3')
# symmetric tuning
SY = pd.read_csv(pp('exp3_symtune_summary_v3.csv')).set_index(['dataset', 'model'])
ST = pd.read_csv(pp('exp3_symtune_tests_v3.csv')).set_index(['dataset', 'quantum'])
for ds, kd in DS.items():
    for m, km in [('vqc_ps', 'PS'), ('vqc_spsa', 'SPSA'), ('vqc_cobyla', 'COB')]:
        reg(f'Sym{km}{kd}', SY.loc[(ds, m)].test_mean, '{:.3f}', rel(pp('exp3_symtune_summary_v3.csv')), f'symmetric-tuning test acc {m} {ds}', '7.3')
        reg(f'Sym{km}{kd}p', ST.loc[(ds, m)].w_p_holm, '{:.3f}', rel(pp('exp3_symtune_tests_v3.csv')), f'Holm p vs val-best classical {m} {ds}', '7.3')
reg('SymSig', int((ST.w_p_holm < 0.05).sum()), '{:d}', rel(pp('exp3_symtune_tests_v3.csv')), 'symtune VQC significantly below classical (of 9)', '7.3')
reg('SymPmax', ST.w_p_holm.max(), '{:.3f}', rel(pp('exp3_symtune_tests_v3.csv')), 'largest Holm p (symtune vs classical)', '7.3')
reg('SymGainMax', ST.vs_pilot_diff.max(), '{:+.3f}', rel(pp('exp3_symtune_tests_v3.csv')), 'largest mean gain of symtune over pilot tuning', '7.3')
reg('SymGainMin', round(float(ST.vs_pilot_diff.min()),3)+0.0, '{:.3f}', rel(pp('exp3_symtune_tests_v3.csv')), 'smallest (most negative) change', '7.3')
reg('SymGainSig', int((ST.vs_pilot_w_p_holm < 0.05).sum()), '{:d}', rel(pp('exp3_symtune_tests_v3.csv')), 'symtune vs pilot changes significant after Holm (of 9)', '7.3')
stc = pd.read_csv(pp('exp3_symtune_selected_v3.csv'))
reg('SymEdge', int((stc[stc.model == 'vqc_spsa'].candidate == 2).sum()), '{:d}', rel(pp('exp3_symtune_selected_v3.csv')), 'SPSA seeds (of 60) selecting a=3.0, beyond the old pilot edge', '7.3')
chk3 = json.load(open(os.path.join(ROOT, 'audit', 'outputs', 'analyse_v3_checks.json')))
reg('SymReproRows', chk3['symtune_reproduction_rows'], '{:d}', 'audit/outputs/analyse_v3_checks.json', 'pilot-candidate runs compared with v2', 'audit')
# evaluation-order noise in symtune vs v2
st_ = pd.read_json(rp('exp3_symtune_v3.jsonl'), lines=True); qv2 = pd.read_json(rp('exp3_quantum_v2.jsonl'), lines=True)
b_ = qv2[(qv2.condition == 'base') & qv2.final & (qv2.model != 'qkm')].set_index(['dataset', 'model', 'seed'])
r_ = st_[st_.candidate == 1].set_index(['dataset', 'model', 'seed']); ix_ = r_.index.intersection(b_.index)
reg('EvalNoise', (r_.loc[ix_].test_acc - b_.loc[ix_].test_acc).abs().mean(), '{:.3f}', rel(rp('exp3_symtune_v3.jsonl')), 'mean |test acc difference| between two evaluations of identical trained parameters (evaluation shot noise)', 'audit')
# QKM rerun and accounting
reg('QKMvalShare', 100 * chk3['qkm_v2_hosttime_val_share_median'], '{:.0f}', 'audit/outputs/analyse_v3_checks.json', 'median share of validation Gram + selection in the v2 QKM host "training" time, %', 'audit')
AC = pd.read_csv(pp('resource_accounting_v3.csv')).set_index(['dataset', 'model'])
for ds, kd in DS.items():
    reg(f'AccInfQKM{kd}', 100 * AC.loc[(ds, 'qkm')].inference_share, '{:.0f}', rel(pp('resource_accounting_v3.csv')), f'QKM inference share of total circuits {ds}', '7.4')
    reg(f'AccInfPS{kd}', 100 * AC.loc[(ds, 'vqc_ps')].inference_share, '{:.1f}', rel(pp('resource_accounting_v3.csv')), f'VQC-PS inference share {ds}', '7.4')
    reg(f'AccTotQKM{kd}', AC.loc[(ds, 'qkm')].total_circuits, '{:,.0f}', rel(pp('resource_accounting_v3.csv')), f'QKM total circuits {ds}', '7.4')
    reg(f'AccTrQKM{kd}', AC.loc[(ds, 'qkm')].train_circuits, '{:,.0f}', rel(pp('resource_accounting_v3.csv')), f'QKM training circuits {ds}', '7.4')
    reg(f'AccPerPredQKM{kd}', AC.loc[(ds, 'qkm')].circuits_per_prediction, '{:.0f}', rel(pp('resource_accounting_v3.csv')), f'QKM circuits per prediction {ds}', '7.4')
_v = AC[AC.index.get_level_values('model') != 'qkm']
reg('AccInfVQCmax', 100 * _v.inference_share.max(), '{:.1f}', rel(pp('resource_accounting_v3.csv')), 'largest VQC inference share over datasets and optimisers', '7.4')
reg('AccInfVQCmin', 100 * _v.inference_share.min(), '{:.1f}', rel(pp('resource_accounting_v3.csv')), 'smallest VQC inference share', '7.4')
# indicator uncertainty: covariance vs independent
Rq3 = pd.read_csv(pp('exp5_rqc.csv'))
reg('RQCcovRatio', (Rq3.sigma_lnR_cov / Rq3.sigma_lnR_eq15).median(), '{:.2f}', rel(pp('exp5_rqc.csv')), 'median ratio sigma_cov / sigma_indep for ln R_QC', '7.5')
reg('RQCcovRatioMin', (Rq3.sigma_lnR_cov / Rq3.sigma_lnR_eq15).min(), '{:.2f}', rel(pp('exp5_rqc.csv')), 'min ratio', '7.5')
reg('RQCcovRatioMax', (Rq3.sigma_lnR_cov / Rq3.sigma_lnR_eq15).max(), '{:.2f}', rel(pp('exp5_rqc.csv')), 'max ratio', '7.5')
Rq3['bh'] = (Rq3.boot_lnR_hi - Rq3.boot_lnR_lo) / 2
reg('RQCbootCovRatio', (Rq3.bh / (1.96 * Rq3.sigma_lnR_cov)).median(), '{:.2f}', rel(pp('exp5_rqc.csv')), 'median bootstrap half-width / (1.96 sigma_cov)', '7.5')
P3 = pd.read_csv(pp('exp5_psi.csv'))
fin = P3[np.isfinite(P3.psi)]
reg('PsiCovRatio', (fin.sigma_cov / fin.sigma_eq17).median(), '{:.2f}', rel(pp('exp5_psi.csv')), 'median sigma_cov / sigma_indep for Psi', '7.5')
reg('PsiResolvedVthree', int(P3.resolved_v3.sum()), '{:d}', rel(pp('exp5_psi.csv')), 'resolved: (a)-(c), CI excludes 0, |Psi| > 2 sigma_cov', '7.5')
_dfd = P3[P3.psi.notna()]
for _k,_n in [('depth_L','Depth'),('iterations','Iter'),('shots_S','Shots')]:
    reg('PsiRes'+_n, int(P3[(P3.path==_k)].resolved_v3.sum()), '{:d}', rel(pp('exp5_psi.csv')), 'resolved pairs on path '+_k, '7.5')
    reg('PsiDef'+_n, int((_dfd.path==_k).sum()), '{:d}', rel(pp('exp5_psi.csv')), 'defined pairs on path '+_k, '7.5')
reg('PsiResNeg', int((P3.resolved_v3 & (P3.psi<0)).sum()), '{:d}', rel(pp('exp5_psi.csv')), 'resolved pairs with negative Psi', '7.5')
reg('PsiResCov', int((P3.reportable & (P3.psi.abs() > 2 * P3.sigma_cov)).sum()), '{:d}', rel(pp('exp5_psi.csv')), 'reportable with |Psi| > 2 sigma_cov', '7.5')
# DES sensitivity
SS3 = json.load(open(pp('sensitivity_summary_v3.json')))
for k_ in ['C1', 'C2', 'C3', 'C3b', 'C4', 'worker_order_holds']:
    reg('Sens' + k_.replace('_', '').replace('3b', 'threeb').replace('1', 'one').replace('2', 'two').replace('3', 'three').replace('4', 'four'), SS3[k_], '{}', rel(pp('sensitivity_summary_v3.json')), k_, '7.2')
reg('SensTests', SS3['tests'], '{:d}', rel(pp('sensitivity_summary_v3.json')), 'paired sensitivity tests', '7.2')
reg('SensFaster', SS3['A_faster_sig'], '{:d}', rel(pp('sensitivity_summary_v3.json')), 'tests where the expected strategy is significantly faster (Holm)', '7.2')
reg('SensSPSAWmax', SS3['spsa_W8_max'], '{:.2f}', rel(pp('sensitivity_summary_v3.json')), 'max SPSA 8-worker speed-up across sensitivity grid', '7.2')
reg('SensEqThreeZero', SS3['eq3_mape_by_tload_lat10ms']['0.0'], '{:.1f}', rel(pp('sensitivity_summary_v3.json')), 'Eq.3 MAPE at t_load=0, 10 ms', '7.2')
reg('SensEqThreeTwo', SS3['eq3_mape_by_tload_lat10ms']['0.002'], '{:.0f}', rel(pp('sensitivity_summary_v3.json')), 'Eq.3 MAPE at t_load=2 ms, 10 ms', '7.2')
reg('SensEqThreeTwoOne', SS3['eq3_mape_by_tload_lat1s']['0.002'], '{:.1f}', rel(pp('sensitivity_summary_v3.json')), 'Eq.3 MAPE at t_load=2 ms, 1 s', '7.2')
reg('SensEqFourMax', SS3['eq4_mape_max'], '{:.1f}', rel(pp('sensitivity_summary_v3.json')), 'max Eq.4 MAPE across sensitivity grid', '7.2')
# seed sensitivity
S1 = pd.read_csv(pp('seed_sensitivity_e3_v3.csv'))
q10 = S1[(S1.model == 'qkm') & (S1.seeds == 10)]
reg('SeedQKMten', f"{q10.frac_sig_uncorrected.min():.2f}--{q10.frac_sig_uncorrected.max():.2f}", '{}', rel(pp('seed_sensitivity_e3_v3.csv')), 'fraction of 10-seed subsets with uncorrected p<0.05 for QKM vs classical (range over datasets)', 'stats')
v5 = S1[(S1.model != 'qkm') & (S1.seeds == 5)]
reg('SeedVQCfive', v5.frac_sig_uncorrected.min(), '{:.2f}', rel(pp('seed_sensitivity_e3_v3.csv')), 'min fraction of 5-seed subsets significant for VQC vs classical', 'stats')
reg('SeedVQCbelow', S1[(S1.model != 'qkm') & (S1.seeds == 5)].frac_quantum_mean_below.min(), '{:.2f}', rel(pp('seed_sensitivity_e3_v3.csv')), 'min fraction of 5-seed subsets with VQC mean below classical', 'stats')
reg('SeedVQCten', S1[(S1.model != 'qkm') & (S1.seeds == 10)].frac_sig_uncorrected.min(), '{:.2f}', rel(pp('seed_sensitivity_e3_v3.csv')), 'min fraction of 10-seed subsets significant for VQC vs classical', 'stats')
E2s = pd.read_csv(pp('seed_sensitivity_e2_v3.csv'))
reg('SeedEtwoTen', E2s[(E2s.seeds == 10) & ~((E2s.workflow == 'kernel') & (E2s.A == 'parallel_session'))].frac_sig_uncorrected.min(), '{:.2f}', rel(pp('seed_sensitivity_e2_v3.csv')), 'min fraction of 10-seed subsets significant for E2 strategy contrasts (excluding the kernel tie)', 'stats')
VF = json.load(open(os.path.join(ROOT, 'audit', 'outputs', 'verify_v3.json')))
reg('VerCorr', VF['E5_consecutive_checkpoint_error_corr_median'], '{:.2f}', 'audit/outputs/verify_v3.json', 'median correlation of error rates at consecutive checkpoints across seeds', '6.7')
reg('VerOptimism', VF['E4_optimism_if_test_selected_mean'], '{:.4f}', 'audit/outputs/verify_v3.json', 'mean optimism if E4 had selected on test', 'audit')

# ---------- write
# ---- v4 audit-driven macros (definitions made explicit; no new experiments) ----
_t = pd.read_csv(rp('exp1_times.csv')); _t['e'] = (_t.T_eq11_aposteriori - _t.T_des) / _t.T_des * 100
reg('EoneMaxAPETen', _t[_t.t_sub == 0.01].e.abs().max(), '{:.1f}', rel(rp('exp1_times.csv')), 'largest single-run |error| of Eq. (3), t_sub = 10 ms', '7.1')
reg('EoneUnderFrac', 100 * (_t.e < 0).mean(), '{:.0f}', rel(rp('exp1_times.csv')), 'share of runs in which Eq. (3) is below the DES', '7.1')
_c = pd.read_csv(rp('exp1_counts.csv')); _c = _c[_c.workflow == 'cobyla']
reg('EoneCobMAPEstd', (abs(_c.circ_eq8_apriori - _c.circ_counted) / _c.circ_counted).mean() * 100, '{:.1f}', rel(rp('exp1_counts.csv')), 'COBYLA MAPE with executed count as denominator', '7.1')
reg('EoneCobMaxstd', (abs(_c.circ_eq8_apriori - _c.circ_counted) / _c.circ_counted).max() * 100, '{:.1f}', rel(rp('exp1_counts.csv')), 'max error, executed denominator', '7.1')
_d = pd.read_csv(rp('exp1_counts.csv'))
reg('TshotMdiff', 100 * (_d.t_shot_des / _d.t_shot_analytic - 1).abs().max(), '{:.2f}', rel(rp('exp1_counts.csv')), 'max relative difference of DES (M-averaged) and analytical t_shot, %', '5')
_s = pd.read_csv(rp('exp2_sensitivity_v3.csv')); _a = _s[_s.part == 'a']
_m = _a.groupby(['workflow', 't_load', 'latency', 'queue', 'strategy']).T_des.mean().unstack()
reg('SensCthreeTie', f"{int((_m.parallel_session <= _m.min(axis=1)).sum())}/{len(_m)}", '{}', rel(rp('exp2_sensitivity_v3.csv')), 'async+session fastest including exact ties', '7.2')
_ex = pd.read_csv(pp('exp4_excluded_incomplete_configs_v4.csv'))
reg('MBexcluded', len(_ex), '{:d}', rel(pp('exp4_excluded_incomplete_configs_v4.csv')), 'E4 candidate configurations excluded for incomplete seeds', '7.4')
_au = os.path.join(ROOT, 'audit', 'outputs')  # release layout
if os.path.exists(os.path.join(_au, 'a03_macro_crosscheck.csv')) and os.path.exists(os.path.join(_au, 'a04_macro_crosscheck.csv')):
    _A = pd.concat([pd.read_csv(os.path.join(_au, f)) for f in ('a03_macro_crosscheck.csv', 'a04_macro_crosscheck.csv', 'a05_macro_crosscheck.csv') if os.path.exists(os.path.join(_au, f))]).drop_duplicates('macro', keep='last')
    reg('AuditChecked', len(_A), '{:d}', 'audit/a03_macro_crosscheck.csv + audit/a04_macro_crosscheck.csv', 'reported numbers independently recomputed by the audit', 'repro')
    reg('AuditMismatch', int((~_A.match.astype(bool)).sum()), '{:d}', 'audit/a03 + a04', 'value discrepancies found', 'repro')
out_tex = os.path.join(ROOT, 'manuscript', 'results_macros.tex')  # release layout
with open(out_tex, 'w') as f:
    f.write('% AUTO-GENERATED by experiment_code/experiments/numbers_registry.py -- do not edit by hand\n')
    for r in REG:
        v = r['value'].replace('%', '\\%')
        f.write('\\newcommand{%s}{%s}\n' % (r['macro'], v))
with open(os.path.join(ROOT, 'audit', 'traceability', 'results_traceability.csv'), 'w', newline='') as f:
    wtr = csv.DictWriter(f, fieldnames=['macro', 'value', 'manuscript_section', 'source', 'computation'])
    wtr.writeheader(); wtr.writerows(REG)
print(len(REG), 'numbers registered')
