"""Variational quantum classifier with parameter-shift, SPSA and COBYLA training.

Every circuit execution goes through `Executor.run`, which counts circuits and shots
independently of the analytical model (used to validate Eq. 8 in Experiment 1) and
logs, per optimiser iteration, how many circuits were executed (the workload trace
consumed by the discrete-event simulator).
"""
from __future__ import annotations
import time
import numpy as np
from scipy.optimize import minimize
from .circuits import simulate_expectations, sample_shots, n_params, gate_counts


class Executor:
    def __init__(self, n, L, S, p2, readout, rng, M=1):
        self.n, self.L, self.S, self.p2, self.readout, self.M = n, L, S, p2, readout, M
        self.rng = rng
        self.n_circuits = 0
        self.n_shots = 0
        self.trace = []          # circuits per synchronisation barrier (training only)
        self._cur = 0
        self.sim_seconds = 0.0   # host time spent simulating (NOT QPU time)
        d = 2 ** n
        self.max_rows = max(1, int(2.0e8 // ((d * d if p2 > 0 else d) * 16)))

    def run(self, x, theta, count=True):
        """Execute K circuits (one per row) for each of M measurement settings; return shot-estimated
        <Z> averaged over settings with setting 0 used for the model output when M == 1."""
        K = x.shape[0]
        t0 = time.perf_counter()
        outs = []
        for m in range(self.M):
            ev = np.empty(K)
            for s in range(0, K, self.max_rows):
                ev[s:s + self.max_rows] = simulate_expectations(x[s:s + self.max_rows], theta[s:s + self.max_rows],
                                                              self.n, self.L, self.p2, self.readout, m_setting=m)
            outs.append(sample_shots(ev, self.S, self.rng))
        self.sim_seconds += time.perf_counter() - t0
        if count:
            self.n_circuits += K * self.M
            self.n_shots += K * self.M * self.S
            self._cur += K * self.M
        return outs[0] if self.M == 1 else np.mean(outs, axis=0)

    def barrier(self):
        self.trace.append(self._cur)
        self._cur = 0


def mse_loss(f, y):
    return np.mean((f - y) ** 2)


class VQC:
    def __init__(self, n, L, optimizer, S=512, p2=0.0, readout=0.0, M=1, seed=0,
                 lr=0.1, spsa_a=0.3, spsa_c=0.2, cobyla_rhobeg=0.5, init_scale=0.1):
        self.n, self.L, self.opt = n, L, optimizer
        self.P = n_params(n, L)
        self.rng = np.random.default_rng(seed)
        self.ex = Executor(n, L, S, p2, readout, self.rng, M=M)
        self.theta = self.rng.uniform(-init_scale * np.pi, init_scale * np.pi, self.P)
        self.lr, self.spsa_a, self.spsa_c, self.rhobeg = lr, spsa_a, spsa_c, cobyla_rhobeg
        self.checkpoints = {}     # iteration -> theta copy
        self.classical_seconds = []  # host time of classical update per iteration

    # ---------- evaluation (not counted as training cost) ----------
    def predict_scores(self, X):
        th = np.repeat(self.theta[None, :], X.shape[0], axis=0)
        return self.ex.run(X, th, count=False)

    def accuracy(self, X, y, theta=None):
        if theta is not None:
            old = self.theta; self.theta = theta
        s = self.predict_scores(X)
        if theta is not None:
            self.theta = old
        pred = np.where(s >= 0, 1, -1)
        return float(np.mean(pred == y))

    # ---------- training ----------
    def fit(self, X, y, iterations, batch_size, checkpoint_at=()):
        ck = set(checkpoint_at)
        if self.opt == 'ps':
            self._fit_ps(X, y, iterations, batch_size, ck)
        elif self.opt == 'spsa':
            self._fit_spsa(X, y, iterations, batch_size, ck)
        elif self.opt == 'cobyla':
            self._fit_cobyla(X, y, iterations, batch_size, ck)
        else:
            raise ValueError(self.opt)
        return self

    def _fit_ps(self, X, y, I, B, ck):
        P = self.P
        m = np.zeros(P); v = np.zeros(P); b1, b2, eps = 0.9, 0.999, 1e-8
        shifts = np.vstack([np.zeros(P)] + [np.pi / 2 * np.eye(P)[k] for k in range(P)]
                           + [-np.pi / 2 * np.eye(P)[k] for k in range(P)])  # (2P+1, P)
        for it in range(1, I + 1):
            idx = self.rng.choice(len(X), size=min(B, len(X)), replace=False)
            xb, yb = X[idx], y[idx]
            nb = len(idx)
            xr = np.repeat(xb, 2 * P + 1, axis=0)
            th = (self.theta[None, :] + shifts)[None, :, :].repeat(nb, axis=0).reshape(-1, P)
            f = self.ex.run(xr, th).reshape(nb, 2 * P + 1)
            self.ex.barrier()
            t0 = time.perf_counter()
            f0, fp, fm = f[:, 0], f[:, 1:P + 1], f[:, P + 1:]
            df = 0.5 * (fp - fm)                         # parameter-shift, Eq. (2)
            g = np.mean(2.0 * (f0 - yb)[:, None] * df, axis=0)   # chain rule for MSE
            m = b1 * m + (1 - b1) * g; v = b2 * v + (1 - b2) * g * g
            mh = m / (1 - b1 ** it); vh = v / (1 - b2 ** it)
            self.theta = self.theta - self.lr * mh / (np.sqrt(vh) + eps)
            self.classical_seconds.append(time.perf_counter() - t0)
            if it in ck:
                self.checkpoints[it] = self.theta.copy()

    def _fit_spsa(self, X, y, I, B, ck):
        P = self.P; A = 0.1 * I
        for it in range(1, I + 1):
            ak = self.spsa_a / (it + A) ** 0.602
            ck_ = self.spsa_c / it ** 0.101
            delta = self.rng.choice([-1.0, 1.0], size=P)
            idx = self.rng.choice(len(X), size=min(B, len(X)), replace=False)
            xb, yb = X[idx], y[idx]
            nb = len(idx)
            th = np.vstack([np.repeat((self.theta + ck_ * delta)[None], nb, 0),
                            np.repeat((self.theta - ck_ * delta)[None], nb, 0)])
            f = self.ex.run(np.vstack([xb, xb]), th)
            self.ex.barrier()
            t0 = time.perf_counter()
            lp, lm = mse_loss(f[:nb], yb), mse_loss(f[nb:], yb)
            g = (lp - lm) / (2 * ck_) * delta
            self.theta = self.theta - ak * g
            self.classical_seconds.append(time.perf_counter() - t0)
            if it in ck:
                self.checkpoints[it] = self.theta.copy()

    def _fit_cobyla(self, X, y, I, B, ck):
        P = self.P
        idx = self.rng.choice(len(X), size=min(B, len(X)), replace=False)
        xb, yb = X[idx], y[idx]
        nb = len(idx)
        state = {'nfev': 0}

        def obj(th):
            state['nfev'] += 1
            f = self.ex.run(xb, np.repeat(th[None], nb, 0))
            self.ex.barrier()
            t0 = time.perf_counter()
            val = mse_loss(f, yb)
            self.classical_seconds.append(time.perf_counter() - t0)
            if state['nfev'] in ck:
                self.checkpoints[state['nfev']] = th.copy()
            return val
        res = minimize(obj, self.theta, method='COBYLA', options={'maxiter': I, 'rhobeg': self.rhobeg})
        self.theta = res.x
        self.nfev = state['nfev']
