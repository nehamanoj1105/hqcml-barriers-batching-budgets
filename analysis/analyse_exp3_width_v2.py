"""Revision v2 (reviewer-driven): compare the readout-only QKM at n = 6, 8 with the validation-selected
classical model on the SAME number of PCA features (classical raw runs already exist for n = 6, 8).
Paired by seed (10 seeds); Holm over the 6 tests."""
import os, sys
import pandas as pd
ROOT = os.path.join(os.path.dirname(__file__), '..'); sys.path.insert(0, os.path.join(ROOT, 'src'))
from hqcml.metrics import paired_test, holm
q = pd.read_json(os.path.join(ROOT, 'results', 'raw', 'exp3_quantum_v2.jsonl'), lines=True)
c = pd.read_json(os.path.join(ROOT, 'results', 'raw', 'exp3_classical.jsonl'), lines=True)
rows = []
for n, cond in [(6, 'q6_ro'), (8, 'q8_ro')]:
    for ds in ['wbcd', 'wine', 'digits']:
        a = q[(q.model == 'qkm') & (q.condition == cond) & (q.dataset == ds) & q.final].sort_values('seed')
        cl = c[(c.dataset == ds) & (c.n == n) & (c.features == 'pca') & c.selected]
        best = cl.groupby('model').val_acc.mean().idxmax()
        b = cl[cl.model == best].set_index('seed').loc[a.seed.values]
        t = paired_test(a.test_acc.values, b.test_acc.values)
        t['n_pairs'] = t.pop('n'); rows.append(dict(n=n, dataset=ds, qkm_mean=a.test_acc.mean(), classical=best, classical_mean=b.test_acc.mean(), **t))
d = pd.DataFrame(rows); d['w_p_holm'] = holm(d.w_p.values)
d.to_csv(os.path.join(ROOT, 'results', 'processed', 'exp3_width_qkm_vs_classical_v2.csv'), index=False)
print(d.round(3).to_string())
