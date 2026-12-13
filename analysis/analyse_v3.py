"""v3 analyses (new raw files are read; earlier raw files are never modified).
 (a) symmetric tuning (exp3_symtune_v3.jsonl): per-seed validation selection over 4 candidates per optimiser,
     reproduction check of the pilot candidate against v2, paired tests vs the validation-best classical model.
 (b) QKM timing rerun (exp3_qkm_timing_v3.jsonl): reproduction check against v2; builds exp3_quantum_v3.jsonl in
     which QKM host training time is the TRAINING Gram time only (v2 value retained in a separate column).
 (c) resource accounting by category (training / validation / test; circuits and shots) for every model.
 (d) seed-count sensitivity of the main E3 and E2 conclusions (subsampling the 20-seed data).
"""
import os, sys, json
import numpy as np, pandas as pd
from scipy import stats
ROOT = os.path.join(os.path.dirname(__file__), '..'); sys.path.insert(0, os.path.join(ROOT, 'src'))
from hqcml.metrics import boot_mean_ci, paired_test, holm
from hqcml.data import make_split
RAW = os.path.join(ROOT, 'results', 'raw'); PROC = os.path.join(ROOT, 'results', 'processed')
q2 = pd.read_json(os.path.join(RAW, 'exp3_quantum_v2.jsonl'), lines=True)
cl = pd.read_json(os.path.join(RAW, 'exp3_classical.jsonl'), lines=True)
cls = cl[cl.selected & (cl.features == 'pca') & (cl.n == 4)]
DS = ['wbcd', 'wine', 'digits']
rep = {}

# ---------------- (a) symmetric tuning
st = pd.read_json(os.path.join(RAW, 'exp3_symtune_v3.jsonl'), lines=True)
PILOT = {'vqc_ps': 1, 'vqc_spsa': 1, 'vqc_cobyla': 1}
base2 = q2[(q2.condition == 'base') & q2.final & (q2.model != 'qkm')].set_index(['dataset', 'model', 'seed'])
rr = st[st.candidate == st.model.map(PILOT)].set_index(['dataset', 'model', 'seed'])
common = rr.index.intersection(base2.index)
rep['symtune_reproduction_rows'] = len(common)
rep['symtune_reproduces_v2_test_acc'] = bool(np.allclose(rr.loc[common].test_acc, base2.loc[common].test_acc))
rep['symtune_reproduces_v2_circuits'] = bool((rr.loc[common].circuits == base2.loc[common].circuits).all())
sel = (st.sort_values(['dataset', 'model', 'seed', 'val_acc', 'candidate'], ascending=[True, True, True, False, True])
         .groupby(['dataset', 'model', 'seed']).head(1))
sel.to_csv(os.path.join(PROC, 'exp3_symtune_selected_v3.csv'), index=False)
rows, tests = [], []
for (ds, m), g in sel.groupby(['dataset', 'model']):
    mt, sd, lo, hi = boot_mean_ci(g.test_acc.values)
    pil = base2.loc[(ds, m)].test_acc
    rows.append(dict(dataset=ds, model=m, n=len(g), test_mean=mt, ci_lo=lo, ci_hi=hi, pilot_mean=pil.mean(),
                     cand_counts=json.dumps(g.candidate.value_counts().sort_index().to_dict()),
                     dev_circuits_4cand=4 * g.circuits.mean()))
    best_c = cl[(cl.dataset == ds) & cl.selected & (cl.features == 'pca') & (cl.n == 4)].groupby('model').val_acc.mean().idxmax()
    b = cls[(cls.dataset == ds) & (cls.model == best_c)].set_index('seed').loc[g.seed.values]
    t = paired_test(g.test_acc.values, b.test_acc.values); t['n_pairs'] = t.pop('n')
    t.update(dataset=ds, quantum=m, classical=best_c, q_mean=g.test_acc.mean(), c_mean=b.test_acc.mean())
    t2 = paired_test(g.sort_values('seed').test_acc.values, pil.sort_index().values)
    t.update(vs_pilot_diff=t2['mean_diff'], vs_pilot_w_p=t2['w_p'])
    tests.append(t)
S = pd.DataFrame(rows); T = pd.DataFrame(tests)
T['w_p_holm'] = holm(T.w_p.values); T['t_p_holm'] = holm(T.t_p.values); T['vs_pilot_w_p_holm'] = holm(T.vs_pilot_w_p.values)
S.to_csv(os.path.join(PROC, 'exp3_symtune_summary_v3.csv'), index=False)
T.to_csv(os.path.join(PROC, 'exp3_symtune_tests_v3.csv'), index=False)
print(S.round(3).to_string()); print(T[['dataset', 'quantum', 'classical', 'q_mean', 'c_mean', 'mean_diff', 'w_p_holm', 'r_rb', 'vs_pilot_diff', 'vs_pilot_w_p_holm']].round(4).to_string())

# ---------------- (b) QKM timing rerun
qt = pd.read_json(os.path.join(RAW, 'exp3_qkm_timing_v3.jsonl'), lines=True).set_index(['dataset', 'condition', 'seed'])
qk2 = q2[q2.model == 'qkm'].set_index(['dataset', 'condition', 'seed'])
ci = qt.index.intersection(qk2.index)
rep['qkm_rerun_rows'] = len(qt); rep['qkm_rerun_matched'] = len(ci)
rep['qkm_rerun_test_acc_identical'] = bool(np.allclose(qt.loc[ci].test_acc, qk2.loc[ci].test_acc, rtol=0, atol=1e-12))
rep['qkm_rerun_val_acc_identical'] = bool(np.allclose(qt.loc[ci].val_acc, qk2.loc[ci].val_acc, rtol=0, atol=1e-12))
rep['qkm_rerun_counts_identical'] = bool((qt.loc[ci].train_circuits == qk2.loc[ci].circuits).all() and
                                         (qt.loc[ci].val_circuits == qk2.loc[ci].val_inference_circuits).all() and
                                         (qt.loc[ci].test_circuits == qk2.loc[ci].test_inference_circuits).all())
share = (qt.loc[ci].host_val_gram_and_selection_s / (qt.loc[ci].host_train_gram_s + qt.loc[ci].host_val_gram_and_selection_s))
rep['qkm_v2_hosttime_val_share_median'] = float(share.median())
q3 = q2.copy()
q3['host_train_plus_val_seconds_v2'] = np.where(q3.model == 'qkm', q3.host_train_seconds_measured, np.nan)
key = list(zip(q3.dataset, q3.condition, q3.seed))
m_qkm = (q3.model == 'qkm').values
for col_src, col_dst in [('host_train_gram_s', 'host_train_seconds_measured'), ('host_val_gram_and_selection_s', 'host_val_seconds_measured'),
                         ('host_test_gram_s', 'host_test_seconds_measured')]:
    vals = np.array([qt.loc[k, col_src] if m else np.nan for k, m in zip(key, m_qkm)], dtype=float)
    q3[col_dst] = np.where(m_qkm, vals, q3[col_dst] if col_dst in q3 else np.nan)
q3['provenance'] = np.where(m_qkm, 'v3_qkm_host_time_split (accuracies identical to v2)', q3.provenance)
with open(os.path.join(RAW, 'exp3_quantum_v3.jsonl'), 'w') as f:
    for r in q3.to_dict(orient='records'):
        f.write(json.dumps(r, default=float) + '\n')

# ---------------- (c) resource accounting at the baseline condition
acc = []
for ds in DS:
    s0 = make_split(ds, 4, 0); Nva, Nte = len(s0['yva']), len(s0['yte'])
    for m in ['vqc_ps', 'vqc_spsa', 'vqc_cobyla', 'qkm']:
        g = q3[(q3.dataset == ds) & (q3.model == m) & (q3.condition == 'base') & q3.final]
        tr = g.circuits.mean()
        if m == 'qkm':
            va = g.val_inference_circuits.mean(); te = g.test_inference_circuits.mean(); per_pred = g.N_train.mean()
        else:
            va, te, per_pred = Nva * 1, Nte * 1, 1
        acc.append(dict(dataset=ds, model=m, train_circuits=tr, val_circuits_one_eval=va, test_circuits=te,
                        total_circuits=tr + va + te, train_shots=512 * tr, val_shots=512 * va, test_shots=512 * te,
                        total_shots=512 * (tr + va + te), inference_share=(va + te) / (tr + va + te),
                        circuits_per_prediction=per_pred,
                        selection_note='QKM: C chosen from 4 values reusing one Gram matrix (no extra circuits); '
                                       'VQC: each extra hyper-parameter candidate repeats training and one validation evaluation'))
A = pd.DataFrame(acc); A.to_csv(os.path.join(PROC, 'resource_accounting_v3.csv'), index=False)
print(A[['dataset', 'model', 'train_circuits', 'val_circuits_one_eval', 'test_circuits', 'total_circuits', 'inference_share', 'circuits_per_prediction']].round(3).to_string())

# ---------------- (d) seed-count sensitivity (subsampling the 20 baseline seeds; 2000 random subsets per k)
rng = np.random.default_rng(7)
qb = q2[(q2.condition == 'base') & q2.final]
sens = []
for ds in DS:
    best_c = cl[(cl.dataset == ds) & cl.selected & (cl.features == 'pca') & (cl.n == 4)].groupby('model').val_acc.mean().idxmax()
    b = cls[(cls.dataset == ds) & (cls.model == best_c)].set_index('seed').test_acc
    for m in ['vqc_ps', 'vqc_spsa', 'vqc_cobyla', 'qkm']:
        a = qb[(qb.dataset == ds) & (qb.model == m)].set_index('seed').test_acc
        d = (a - b.loc[a.index]).values
        for k in (5, 10, 15, 20):
            sig, neg = 0, 0
            for _ in range(2000 if k < 20 else 1):
                idx = rng.choice(20, k, replace=False) if k < 20 else np.arange(20)
                dd = d[idx]
                p = stats.wilcoxon(dd).pvalue if np.any(dd != 0) else 1.0
                sig += p < 0.05; neg += dd.mean() < 0
            n_ = 2000 if k < 20 else 1
            sens.append(dict(dataset=ds, model=m, seeds=k, frac_sig_uncorrected=sig / n_, frac_quantum_mean_below=neg / n_))
SS = pd.DataFrame(sens); SS.to_csv(os.path.join(PROC, 'seed_sensitivity_e3_v3.csv'), index=False)
print(SS.pivot_table(index=['dataset', 'model'], columns='seeds', values='frac_sig_uncorrected').round(2).to_string())
d2 = pd.concat([pd.read_csv(os.path.join(RAW, 'exp2_des.csv')).query('key_comparison'), pd.read_csv(os.path.join(RAW, 'exp2_des_parallel_session_v2.csv'))])
e2 = []
for wf, g in d2.groupby('workflow'):
    Tt = {s: gg.set_index('seed').T_des.sort_index().values for s, gg in g.groupby('strategy')}
    for a_, b_ in [('session', 'batched'), ('parallel', 'session'), ('parallel_session', 'parallel')]:
        for k in (5, 10, 20):
            sig = 0
            for _ in range(2000 if k < 20 else 1):
                idx = rng.choice(20, k, replace=False) if k < 20 else np.arange(20)
                sig += stats.wilcoxon(Tt[a_][idx], Tt[b_][idx]).pvalue < 0.05
            e2.append(dict(workflow=wf, A=a_, B=b_, seeds=k, frac_sig_uncorrected=sig / (2000 if k < 20 else 1)))
E2 = pd.DataFrame(e2); E2.to_csv(os.path.join(PROC, 'seed_sensitivity_e2_v3.csv'), index=False)
print(E2.pivot_table(index=['workflow', 'A', 'B'], columns='seeds', values='frac_sig_uncorrected').round(2).to_string())
json.dump(rep, open(os.path.join(ROOT, 'audit', 'outputs', 'analyse_v3_checks.json'), 'w'), indent=1)
print(json.dumps(rep, indent=1))
