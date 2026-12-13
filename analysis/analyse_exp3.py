"""Processed tables and statistics for Experiment 3 (from results/raw/exp3_*.jsonl)."""
import os, sys, json
import numpy as np, pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
from hqcml.metrics import mean_ci, boot_mean_ci, boot_mean_ci_pct, paired_test, holm
ROOT = os.path.join(os.path.dirname(__file__), '..')
RAW = os.path.join(ROOT, 'results', 'raw'); PROC = os.path.join(ROOT, 'results', 'processed')


def load():
    q = pd.read_json(os.path.join(RAW, 'exp3_quantum_v3.jsonl'), lines=True)  # v4: v3 file (v2 accuracies + corrected QKM host time)
    c = pd.read_json(os.path.join(RAW, 'exp3_classical.jsonl'), lines=True)
    return q, c


if __name__ == '__main__':
    q, c = load()
    qf = q[q.final]
    # --- descriptive: final test accuracy per dataset/model/condition
    rows = []
    for (ds, m, cond), g in qf.groupby(['dataset', 'model', 'condition']):
        mt, sd, lo, hi = boot_mean_ci(g.test_acc.values)          # v4: BCa bootstrap interval (bounded)
        _, _, plo, phi = boot_mean_ci_pct(g.test_acc.values)        # v3 percentile interval kept
        _, _, tlo, thi = mean_ci(g.test_acc.values)                 # v2 t-interval kept for the record
        rows.append(dict(dataset=ds, model=m, condition=cond, n_seeds=len(g), test_mean=mt, test_sd=sd, ci_lo=lo, ci_hi=hi, pci_lo=plo, pci_hi=phi, tci_lo=tlo, tci_hi=thi,
                         val_mean=g.val_acc.mean(), circuits_mean=g.circuits.mean(), shots_mean=g.shots.mean(),
                         host_train_s_mean=g.host_train_seconds_measured.mean()))
    desc = pd.DataFrame(rows)
    desc.to_csv(os.path.join(PROC, 'exp3_quantum_summary.csv'), index=False)
    cs = c[c.selected]
    crow = []
    for (ds, feat, n, m), g in cs.groupby(['dataset', 'features', 'n', 'model']):
        mt, sd, lo, hi = boot_mean_ci(g.test_acc.values)
        _, _, plo, phi = boot_mean_ci_pct(g.test_acc.values)
        _, _, tlo, thi = mean_ci(g.test_acc.values)
        crow.append(dict(dataset=ds, features=feat, n=n, model=m, n_seeds=len(g), test_mean=mt, test_sd=sd, ci_lo=lo,
                         ci_hi=hi, pci_lo=plo, pci_hi=phi, tci_lo=tlo, tci_hi=thi, val_mean=g.val_acc.mean(), host_tuning_s_mean=g.host_tuning_seconds_measured.mean()))
    cdesc = pd.DataFrame(crow)
    cdesc.to_csv(os.path.join(PROC, 'exp3_classical_summary.csv'), index=False)
    print(desc[desc.condition == 'base'].round(4).to_string())
    print(cdesc[(cdesc.n == 4)].round(4).to_string())

    # --- key comparison at the baseline condition (20 seeds): each quantum model vs each classical model,
    #     same PCA-4 features and same split per seed. Best classical = highest MEAN VALIDATION accuracy.
    tests = []
    for ds in qf.dataset.unique():
        cl = cs[(cs.dataset == ds) & (cs.features == 'pca') & (cs.n == 4)]
        best_c = cl.groupby('model').val_acc.mean().idxmax()
        for qm in sorted(qf.model.unique()):
            a = qf[(qf.dataset == ds) & (qf.model == qm) & (qf.condition == 'base')].sort_values('seed')
            for cm in list(cl.model.unique()):
                b = cl[cl.model == cm].set_index('seed').loc[a.seed.values]
                t = paired_test(a.test_acc.values, b.test_acc.values)
                t.update(dataset=ds, quantum=qm, classical=cm, classical_is_val_best=(cm == best_c),
                         q_mean=a.test_acc.mean(), c_mean=b.test_acc.mean())
                tests.append(t)
    T = pd.DataFrame(tests)
    T['w_p_holm'] = holm(T.w_p.values)          # v2/v3 family: all 48 comparisons (kept as SECONDARY family)
    T['t_p_holm'] = holm(T.t_p.values)
    # v4: PRIMARY family = the 12 comparisons against the validation-selected classical model (the hypotheses
    #     of RQ3); the other 36 comparisons form the secondary family above.
    pm = T.classical_is_val_best.values
    T['family'] = np.where(pm, 'primary', 'secondary')
    T['w_p_holm_primary'] = np.nan; T['t_p_holm_primary'] = np.nan
    T.loc[pm, 'w_p_holm_primary'] = holm(T.loc[pm, 'w_p'].values)
    T.loc[pm, 't_p_holm_primary'] = holm(T.loc[pm, 't_p'].values)
    T.to_csv(os.path.join(PROC, 'exp3_base_quantum_vs_classical_tests.csv'), index=False)
    print(T[T.classical_is_val_best][['dataset', 'quantum', 'classical', 'q_mean', 'c_mean', 'mean_diff', 'w_p', 'w_p_holm', 'dz', 'r_rb']].round(4).to_string())

    # --- factor effects: each non-base level vs base, paired on seeds 0-9, per dataset x model; Holm within family
    eff = []
    for (ds, m), g in qf.groupby(['dataset', 'model']):
        base = g[g.condition == 'base'].set_index('seed')
        for cond in g.condition.unique():
            if cond == 'base':
                continue
            ref = base
            if cond in ('q6_ro', 'q8_ro'):
                ref = g[g.condition == 'q4_ro'].set_index('seed')   # qubit sweep compared within readout-only family
            o = g[g.condition == cond].set_index('seed')
            s = sorted(set(o.index) & set(ref.index))
            t = paired_test(o.loc[s].test_acc.values, ref.loc[s].test_acc.values)
            t.update(dataset=ds, model=m, condition=cond, reference='q4_ro' if cond in ('q6_ro', 'q8_ro') else 'base',
                     cond_mean=o.loc[s].test_acc.mean(), ref_mean=ref.loc[s].test_acc.mean())
            eff.append(t)
    E = pd.DataFrame(eff)
    E['w_p_holm'] = holm(E.w_p.values)
    E['t_p_holm'] = holm(E.t_p.values)
    E.to_csv(os.path.join(PROC, 'exp3_factor_effects.csv'), index=False)
    print(E[E.w_p_holm < 0.05][['dataset', 'model', 'condition', 'reference', 'cond_mean', 'ref_mean', 'w_p_holm', 'dz']].round(4).to_string())
    print('significant factor effects after Holm:', int((E.w_p_holm < 0.05).sum()), 'of', len(E))
