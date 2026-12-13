"""Circuit generator: angle encoding + layered RY/RZ + ring-CNOT ansatz.

Architecture (documented in the methodology report):
  1. Encoding: RY(x_j) on qubit j, j = 0..n-1 (angle encoding, features in [0, pi]).
  2. L variational layers; layer l applies RY(theta) then RZ(theta) on every qubit,
     followed by a ring of CNOTs (j -> j+1 mod n; a single CNOT for n = 2).
  3. Optional basis-change rotation on qubit 0 for measurement setting m
     (m = 0: Z, m = 1: X via RY(-pi/2), m = 2: Y via RX(pi/2), m = 3: Z again on qubit 1).
  4. Observable: Z on the measured qubit; readout error r rescales <Z> by (1-2r).
P = 2 * n * L trainable parameters.
"""
from __future__ import annotations
import numpy as np
from .simulator import ry_mats, rz_mats, rx_mats, cnot_perm, make_backend


def ring_pairs(n):
    if n == 1:
        return []
    if n == 2:
        return [(0, 1)]
    return [(j, (j + 1) % n) for j in range(n)]


def n_params(n, L):
    return 2 * n * L


def gate_counts(n, L, m_setting=0):
    """Return (single-qubit gates, two-qubit gates, layer depth) of the compiled circuit."""
    g2 = L * len(ring_pairs(n))
    g1 = n + 2 * n * L + (1 if m_setting in (1, 2) else 0)
    depth = 1 + L * (2 + len(ring_pairs(n))) + (1 if m_setting in (1, 2) else 0)
    return g1, g2, depth


def simulate_expectations(x, theta, n, L, p2=0.0, readout=0.0, m_setting=0):
    """Exact expectation values for K circuits.
    x: (K, n) encoding angles; theta: (K, P) parameters. Returns (K,) <Z> after readout error."""
    x = np.atleast_2d(x); theta = np.atleast_2d(theta)
    K = x.shape[0]
    noisy = p2 > 0
    be = make_backend(n, K, noisy)
    for j in range(n):
        be.apply_1q(j, ry_mats(x[:, j]))
    pairs = ring_pairs(n)
    perms = [cnot_perm(n, a, b) for a, b in pairs]
    k = 0
    for _ in range(L):
        for j in range(n):
            be.apply_1q(j, ry_mats(theta[:, k])); k += 1
            be.apply_1q(j, rz_mats(theta[:, k])); k += 1
        for (a, b), perm in zip(pairs, perms):
            be.apply_perm(perm)
            be.depolarize_2q(a, b, p2)
    qubit = 0
    if m_setting == 1:
        be.apply_1q(0, ry_mats(np.full(K, -np.pi / 2)))
    elif m_setting == 2:
        be.apply_1q(0, rx_mats(np.full(K, np.pi / 2)))
    elif m_setting == 3:
        qubit = 1 if n > 1 else 0
    ez = be.expect_z(qubit)
    return (1.0 - 2.0 * readout) * ez


def sample_shots(expect, S, rng):
    """Binomial shot sampling of a +/-1 observable with mean `expect`."""
    p1 = np.clip((1.0 - expect) / 2.0, 0.0, 1.0)
    k = rng.binomial(S, p1)
    return 1.0 - 2.0 * k / S


def kernel_overlap_probs(xa, xb, n, L_enc=1, p2=0.0, readout=0.0):
    """Fidelity kernel via the compute-uncompute test: U(xb)^dagger U(xa)|0>, probability of |0...0>.
    Feature map: L_enc repetitions of [RY(x_j) on each qubit + ring CNOT].
    Readout error: each qubit flips independently with prob r; P(all zeros observed) computed exactly."""
    xa = np.atleast_2d(xa); xb = np.atleast_2d(xb)
    K = xa.shape[0]
    noisy = p2 > 0
    be = make_backend(n, K, noisy)
    pairs = ring_pairs(n); perms = [cnot_perm(n, a, b) for a, b in pairs]
    inv = [np.argsort(pm) for pm in perms]
    for _ in range(L_enc):
        for j in range(n):
            be.apply_1q(j, ry_mats(xa[:, j]))
        for (a, b), pm in zip(pairs, perms):
            be.apply_perm(pm); be.depolarize_2q(a, b, p2)
    for _ in range(L_enc):
        for (a, b), pm in reversed(list(zip(pairs, inv))):
            be.apply_perm(pm); be.depolarize_2q(a, b, p2)
        for j in range(n):
            be.apply_1q(j, ry_mats(-xb[:, j]))
    probs = be.probs()  # (K, 2^n)
    if readout > 0:
        # probability of observing all-zeros given true outcome with Hamming weight w
        idx = np.arange(2 ** n)
        w = np.array([bin(i).count('1') for i in idx])
        obs0 = (readout ** w) * ((1 - readout) ** (n - w))
        return probs @ obs0
    return probs[:, 0]
