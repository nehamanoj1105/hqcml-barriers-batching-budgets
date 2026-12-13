"""Dataset manager: reproducible, leakage-free preprocessing.

Pipeline (fitted on the training split only):
  StandardScaler -> PCA(n_components = n_qubits) -> MinMaxScaler to [0, pi] (test/val clipped).
Splits: stratified 60/20/20 train/validation/test, one split per seed.
Labels: {-1, +1}.

Datasets
  wbcd   : Wisconsin Diagnostic Breast Cancer (sklearn), malignant(+1) vs benign(-1)
  wine   : Wine recognition (sklearn), class 0 (+1) vs classes 1-2 (-1)
  digits : SUBSTITUTE for Fashion-MNIST (not downloadable offline): sklearn Digits 8x8,
           binary subset 3 (+1) vs 8 (-1)
"""
from __future__ import annotations
import numpy as np
from sklearn.datasets import load_breast_cancer, load_wine, load_digits
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler, MinMaxScaler
from sklearn.decomposition import PCA


def load_raw(name):
    if name == 'wbcd':
        d = load_breast_cancer(); X, y = d.data, np.where(d.target == 0, 1, -1)
    elif name == 'wine':
        d = load_wine(); X, y = d.data, np.where(d.target == 0, 1, -1)
    elif name == 'digits':
        d = load_digits(); m = np.isin(d.target, [3, 8])
        X, y = d.data[m], np.where(d.target[m] == 3, 1, -1)
    else:
        raise ValueError(name)
    return X.astype(float), y.astype(int)


def make_split(name, n_features, seed):
    X, y = load_raw(name)
    Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.2, stratify=y, random_state=seed)
    Xtr, Xva, ytr, yva = train_test_split(Xtr, ytr, test_size=0.25, stratify=ytr, random_state=seed)
    sc = StandardScaler().fit(Xtr)
    pca = PCA(n_components=n_features, random_state=seed).fit(sc.transform(Xtr))
    mm = MinMaxScaler(feature_range=(0, np.pi)).fit(pca.transform(sc.transform(Xtr)))
    f = lambda A: np.clip(mm.transform(pca.transform(sc.transform(A))), 0, np.pi)
    return dict(Xtr=f(Xtr), ytr=ytr, Xva=f(Xva), yva=yva, Xte=f(Xte), yte=yte,
                Xtr_full=sc.transform(Xtr), Xva_full=sc.transform(Xva), Xte_full=sc.transform(Xte))
