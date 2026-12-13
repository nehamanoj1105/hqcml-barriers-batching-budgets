"""Classical baselines with an equal tuning budget.

Each model has exactly 4 candidate hyperparameter configurations (same budget as the
quantum models, which are also given 4 candidates in Experiment 4). Selection uses the
fixed validation split (not the test split); the selected model is refitted on the
training split and evaluated once on the test split. Host wall-clock times are MEASURED.
"""
from __future__ import annotations
import time
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.svm import SVC
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier

GRIDS = {
    'logreg': [dict(C=c) for c in (0.01, 0.1, 1.0, 10.0)],
    'svm_rbf': [dict(C=c, gamma=g) for c in (1.0, 10.0) for g in ('scale', 0.1)],
    'rf': [dict(n_estimators=n, max_depth=d) for n in (50, 200) for d in (3, None)],
    'gb': [dict(n_estimators=n, learning_rate=lr) for n in (50, 150) for lr in (0.05, 0.2)],
}


def make(name, params, seed):
    if name == 'logreg':
        return LogisticRegression(max_iter=2000, **params)
    if name == 'svm_rbf':
        return SVC(kernel='rbf', **params)
    if name == 'rf':
        return RandomForestClassifier(random_state=seed, n_jobs=1, **params)
    if name == 'gb':
        return GradientBoostingClassifier(random_state=seed, **params)
    raise ValueError(name)


def run_baseline(name, Xtr, ytr, Xva, yva, Xte, yte, seed):
    """Returns per-candidate rows (val/test acc and measured fit time) and the selected result."""
    rows = []
    for k, params in enumerate(GRIDS[name]):
        m = make(name, params, seed)
        t0 = time.perf_counter(); m.fit(Xtr, ytr); tfit = time.perf_counter() - t0
        rows.append(dict(model=name, cand=k, params=str(params), val_acc=float(m.score(Xva, yva)),
                         test_acc=float(m.score(Xte, yte)), fit_seconds_measured=tfit))
    best = max(rows, key=lambda r: (r['val_acc'], -r['cand']))
    return rows, best
