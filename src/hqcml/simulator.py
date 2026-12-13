"""Exact batched quantum circuit simulator (NumPy).

Two back-ends share one interface:
  * StateVector  - pure states, shape (K, 2**n)
  * DensityMatrix - mixed states, shape (K, 2**n, 2**n); supports the
    two-qubit depolarising channel used in the experiments.

Qubit 0 is the most significant bit of the basis-state index.
Every row k of a batch can carry its own rotation angle, so one call
simulates many circuits (different data points and shifted parameters).
"""
from __future__ import annotations
import numpy as np

CDT = np.complex128


def ry_mats(theta):
    theta = np.asarray(theta, dtype=float)
    c, s = np.cos(theta / 2), np.sin(theta / 2)
    m = np.empty(theta.shape + (2, 2), dtype=CDT)
    m[..., 0, 0] = c; m[..., 0, 1] = -s; m[..., 1, 0] = s; m[..., 1, 1] = c
    return m


def rz_mats(theta):
    theta = np.asarray(theta, dtype=float)
    m = np.zeros(theta.shape + (2, 2), dtype=CDT)
    m[..., 0, 0] = np.exp(-0.5j * theta); m[..., 1, 1] = np.exp(0.5j * theta)
    return m


def rx_mats(theta):
    theta = np.asarray(theta, dtype=float)
    c, s = np.cos(theta / 2), np.sin(theta / 2)
    m = np.empty(theta.shape + (2, 2), dtype=CDT)
    m[..., 0, 0] = c; m[..., 0, 1] = -1j * s; m[..., 1, 0] = -1j * s; m[..., 1, 1] = c
    return m


def cnot_perm(n, control, target):
    idx = np.arange(2 ** n)
    cbit = (idx >> (n - 1 - control)) & 1
    return np.where(cbit == 1, idx ^ (1 << (n - 1 - target)), idx)


def z_diag(n, qubit):
    idx = np.arange(2 ** n)
    return 1.0 - 2.0 * ((idx >> (n - 1 - qubit)) & 1)


class StateVector:
    def __init__(self, n, K):
        self.n = n
        self.psi = np.zeros((K, 2 ** n), dtype=CDT)
        self.psi[:, 0] = 1.0

    def apply_1q(self, q, mats):
        """mats: (K,2,2) or (2,2)."""
        n, K = self.n, self.psi.shape[0]
        if mats.ndim == 2:
            mats = np.broadcast_to(mats, (K, 2, 2))
        a, c = 2 ** q, 2 ** (n - q - 1)
        v = self.psi.reshape(K, a, 2, c)
        self.psi = np.einsum('kij,kajc->kaic', mats, v).reshape(K, -1)

    def apply_perm(self, perm):
        self.psi = self.psi[:, perm]

    def depolarize_2q(self, q1, q2, p):
        if p > 0:
            raise ValueError("StateVector backend cannot represent depolarising noise")

    def probs(self):
        return np.abs(self.psi) ** 2

    def expect_z(self, qubit):
        return self.probs() @ z_diag(self.n, qubit)


class DensityMatrix:
    def __init__(self, n, K):
        self.n = n
        d = 2 ** n
        self.rho = np.zeros((K, d, d), dtype=CDT)
        self.rho[:, 0, 0] = 1.0

    def apply_1q(self, q, mats):
        n, K = self.n, self.rho.shape[0]
        d = 2 ** n
        if mats.ndim == 2:
            mats = np.broadcast_to(mats, (K, 2, 2))
        a, c = 2 ** q, 2 ** (n - q - 1)
        r = self.rho.reshape(K, a, 2, c, d)
        r = np.einsum('kij,kajcd->kaicd', mats, r).reshape(K, d, d)
        r = r.reshape(K, d, a, 2, c)
        r = np.einsum('kij,kdajc->kdaic', mats.conj(), r).reshape(K, d, d)
        self.rho = r

    def apply_perm(self, perm):
        self.rho = self.rho[:, perm][:, :, perm]

    def depolarize_2q(self, q1, q2, p):
        """rho -> (1-p) rho + p/15 * sum_{P != II} P rho P on qubits (q1,q2).
        Uses sum_{all 16 P} P rho P = 4 * Tr_{q1q2}(rho) (x) I_{q1q2}."""
        if p <= 0:
            return
        n, K = self.n, self.rho.shape[0]
        r = self.rho.reshape((K,) + (2,) * (2 * n))
        # axes: 1..n row qubits, n+1..2n column qubits
        # explicit partial trace via einsum letters
        letters = 'abcdefghijklmnopqrstuvwxyz'
        row = list(letters[:n]); col = list(letters[n:2 * n])
        col_t = col.copy(); col_t[q1] = row[q1]; col_t[q2] = row[q2]
        out = [x for i, x in enumerate(row) if i not in (q1, q2)] + [x for i, x in enumerate(col) if i not in (q1, q2)]
        red = np.einsum('Z' + ''.join(row) + ''.join(col_t) + '->Z' + ''.join(out), r)
        # re-embed: T = red (x) I on (q1,q2)
        eye = np.eye(2, dtype=CDT)
        T = np.einsum('Z' + ''.join(out) + ',' + row[q1] + col[q1] + ',' + row[q2] + col[q2] + '->Z' + ''.join(row) + ''.join(col),
                      red, eye, eye)
        T = T.reshape(K, 2 ** n, 2 ** n)
        self.rho = (1.0 - p - p / 15.0) * self.rho + (4.0 * p / 15.0) * T

    def probs(self):
        return np.real(np.einsum('kii->ki', self.rho))

    def expect_z(self, qubit):
        return self.probs() @ z_diag(self.n, qubit)


def make_backend(n, K, noisy):
    return DensityMatrix(n, K) if noisy else StateVector(n, K)
