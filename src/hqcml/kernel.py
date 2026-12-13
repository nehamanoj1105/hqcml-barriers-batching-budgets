"""Fidelity quantum-kernel classifier (QKM) with circuit counting."""
from __future__ import annotations
import time
import numpy as np
from sklearn.svm import SVC
from .circuits import kernel_overlap_probs, sample_shots


class QKernel:
    def __init__(self, n, L_enc=1, S=512, p2=0.0, readout=0.0, seed=0):
        self.n, self.L_enc, self.S, self.p2, self.readout = n, L_enc, S, p2, readout
        self.rng = np.random.default_rng(seed)
        self.n_circuits = 0
        self.sim_seconds = 0.0
        d = 2 ** n
        self.max_rows = max(1, int(2.0e8 // ((d * d if p2 > 0 else d) * 16)))

    def _estimate(self, xa, xb):
        t0 = time.perf_counter()
        K = xa.shape[0]
        p0 = np.empty(K)
        for s in range(0, K, self.max_rows):
            p0[s:s + self.max_rows] = kernel_overlap_probs(xa[s:s + self.max_rows], xb[s:s + self.max_rows],
                                                           self.n, self.L_enc, self.p2, self.readout)
        k = self.rng.binomial(self.S, np.clip(p0, 0, 1)) / self.S
        self.sim_seconds += time.perf_counter() - t0
        self.n_circuits += K
        return k

    def gram_train(self, X):
        N = len(X)
        iu = np.triu_indices(N, 1)
        vals = self._estimate(X[iu[0]], X[iu[1]])   # N(N-1)/2 circuits
        G = np.eye(N)                               # diagonal fixed to 1 (convention, see mapping report)
        G[iu] = vals; G[(iu[1], iu[0])] = vals
        self.n_train_circuits = len(vals)
        return G

    def gram_cross(self, Xa, Xb):
        ia, ib = np.meshgrid(np.arange(len(Xa)), np.arange(len(Xb)), indexing='ij')
        vals = self._estimate(Xa[ia.ravel()], Xb[ib.ravel()])
        return vals.reshape(len(Xa), len(Xb))

    def fit(self, X, y, C=1.0):
        self.Xtr = X
        self.G = self.gram_train(X)
        self.svc = SVC(kernel='precomputed', C=C).fit(self.G, y)
        return self

    def accuracy(self, X, y):
        Kx = self.gram_cross(X, self.Xtr)
        return float(np.mean(self.svc.predict(Kx) == y))
