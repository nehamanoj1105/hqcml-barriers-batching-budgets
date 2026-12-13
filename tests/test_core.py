"""Stage 3 unit tests: simulator, noise channels, readout, gradients, counters vs. Eq. (8),
DES vs. Eq. (11) in its stated regime, and statistics helpers."""
import math
import sys, os
import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
from hqcml.simulator import StateVector, DensityMatrix, ry_mats, rz_mats, rx_mats, cnot_perm
from hqcml.circuits import simulate_expectations, sample_shots, kernel_overlap_probs, n_params, gate_counts
from hqcml.vqc import VQC
from hqcml.kernel import QKernel
from hqcml import analytic as an
from hqcml.des import DESConfig, simulate
from hqcml.metrics import holm, psi_hat, r_qc, paired_test, mean_ci, psi_sigma

RNG = np.random.default_rng(1234)


# ---------------- simulator ----------------
@pytest.mark.parametrize('theta', [0.0, 0.3, 1.2, np.pi / 2, 2.5, np.pi])
def test_ry_expectation_cos(theta):
    ez = simulate_expectations(np.array([[theta]]), np.zeros((1, 0)), n=1, L=0)
    assert ez[0] == pytest.approx(np.cos(theta), abs=1e-12)


def test_rx_rz_unitary():
    for f in (ry_mats, rz_mats, rx_mats):
        U = f(0.7)
        assert np.allclose(U @ U.conj().T, np.eye(2))


def test_cnot_truth_table():
    n = 2
    perm = cnot_perm(n, 0, 1)
    for basis, expected in [(0, 0), (1, 1), (2, 3), (3, 2)]:
        sv = StateVector(n, 1); sv.psi[:] = 0; sv.psi[0, basis] = 1
        sv.apply_perm(perm)
        assert np.argmax(np.abs(sv.psi[0])) == expected


@pytest.mark.parametrize('n,L', [(2, 1), (3, 2), (4, 2)])
def test_statevector_equals_densitymatrix_noiseless(n, L):
    K = 5
    x = RNG.uniform(0, np.pi, (K, n)); th = RNG.uniform(-np.pi, np.pi, (K, n_params(n, L)))
    sv = simulate_expectations(x, th, n, L, p2=0.0)
    dm = simulate_expectations(x, th, n, L, p2=1e-14)     # forces density-matrix backend
    assert np.allclose(sv, dm, atol=1e-10)


def _pauli_sum_channel(rho, n, q1, q2, p):
    I = np.eye(2); X = np.array([[0, 1], [1, 0]]); Y = np.array([[0, -1j], [1j, 0]]); Z = np.diag([1, -1])
    paulis = [I, X, Y, Z]
    out = (1 - p) * rho
    for a in range(4):
        for b in range(4):
            if a == 0 and b == 0:
                continue
            ops = [np.eye(2)] * n
            ops = list(ops); ops[q1] = paulis[a]; ops[q2] = paulis[b]
            P = ops[0]
            for o in ops[1:]:
                P = np.kron(P, o)
            out = out + p / 15 * P @ rho @ P.conj().T
    return out


@pytest.mark.parametrize('q1,q2', [(0, 1), (1, 2), (0, 2), (2, 0)])
def test_depolarising_matches_explicit_pauli_sum(q1, q2):
    n = 3
    A = RNG.normal(size=(8, 8)) + 1j * RNG.normal(size=(8, 8))
    rho = A @ A.conj().T; rho /= np.trace(rho)
    dm = DensityMatrix(n, 1); dm.rho = rho[None].copy()
    dm.depolarize_2q(q1, q2, 0.07)
    ref = _pauli_sum_channel(rho, n, q1, q2, 0.07)
    assert np.allclose(dm.rho[0], ref, atol=1e-12)
    assert np.trace(dm.rho[0]).real == pytest.approx(1.0)
    assert np.allclose(dm.rho[0], dm.rho[0].conj().T)
    assert np.linalg.eigvalsh(dm.rho[0]).min() > -1e-12


def test_depolarising_full_mixing_limit():
    # p = 15/16 makes the two-qubit channel fully depolarising: rho -> I/4 on a 2-qubit system
    dm = DensityMatrix(2, 1)
    dm.apply_1q(0, ry_mats(0.9)); dm.apply_perm(cnot_perm(2, 0, 1))
    dm.depolarize_2q(0, 1, 15 / 16)
    assert np.allclose(dm.rho[0], np.eye(4) / 4, atol=1e-12)


def test_eq13_global_depolarising_reference():
    # n = 2, one CNOT: the channel after the CNOT is global, so Eq. (13) is exact with F = 1 - 16p/15
    x = np.array([[0.4, 1.1]]); th = np.array([[0.3, -0.2, 0.5, 0.9]])
    ideal = simulate_expectations(x, th, 2, 1, p2=0.0)
    for p in (0.001, 0.01, 0.1):
        noisy = simulate_expectations(x, th, 2, 1, p2=p)
        F = 1 - 16 * p / 15
        assert noisy[0] == pytest.approx(F * ideal[0], abs=1e-12)


@pytest.mark.parametrize('r', [0.0, 0.01, 0.05, 0.2])
def test_readout_scaling(r):
    x = RNG.uniform(0, np.pi, (3, 4)); th = RNG.uniform(-1, 1, (3, n_params(4, 1)))
    base = simulate_expectations(x, th, 4, 1)
    assert np.allclose(simulate_expectations(x, th, 4, 1, readout=r), (1 - 2 * r) * base)


def test_shot_sampling_mean_and_eq6_variance():
    rng = np.random.default_rng(0)
    e, S, R = 0.37, 256, 200000
    est = sample_shots(np.full(R, e), S, rng)
    assert est.mean() == pytest.approx(e, abs=3e-3)
    assert est.var() == pytest.approx((1 - e ** 2) / S, rel=0.02)     # Eq. (6), sigma^2 = 1 - <Z>^2
    assert est.var() <= 1.0 / (2 * S) * 2 + 1e-9                        # consistent with Eq. (7) per shifted term


def test_parameter_shift_equals_finite_difference():
    n, L = 3, 2
    P = n_params(n, L)
    x = RNG.uniform(0, np.pi, (1, n)); th = RNG.uniform(-np.pi, np.pi, P)
    for p2 in (0.0, 0.01):
        for k in range(P):
            e = np.zeros(P); e[k] = 1
            ps = 0.5 * (simulate_expectations(x, (th + np.pi / 2 * e)[None], n, L, p2)
                        - simulate_expectations(x, (th - np.pi / 2 * e)[None], n, L, p2))[0]
            h = 1e-5
            fd = ((simulate_expectations(x, (th + h * e)[None], n, L, p2)
                   - simulate_expectations(x, (th - h * e)[None], n, L, p2)) / (2 * h))[0]
            assert ps == pytest.approx(fd, abs=1e-7)


def test_kernel_matches_statevector_overlap_and_diagonal():
    n = 3
    xa = RNG.uniform(0, np.pi, (4, n)); xb = RNG.uniform(0, np.pi, (4, n))
    k = kernel_overlap_probs(xa, xb, n, L_enc=2)

    def state(x):
        sv = StateVector(n, 1)
        for _ in range(2):
            for j in range(n):
                sv.apply_1q(j, ry_mats(np.array([x[j]])))
            for a, b in [(0, 1), (1, 2), (2, 0)]:
                sv.apply_perm(cnot_perm(n, a, b))
        return sv.psi[0]
    ref = np.array([abs(np.vdot(state(b), state(a))) ** 2 for a, b in zip(xa, xb)])
    assert np.allclose(k, ref, atol=1e-12)
    assert np.allclose(kernel_overlap_probs(xa, xa, n, 2), 1.0)
    # noise lowers the diagonal below 1 (documented convention: diagonal fixed to 1)
    assert np.all(kernel_overlap_probs(xa, xa, n, 2, p2=0.01) < 1.0)


# ---------------- counters vs. Eq. (8) ----------------
@pytest.mark.parametrize('opt', ['ps', 'spsa', 'cobyla'])
@pytest.mark.parametrize('M', [1, 2])
def test_executor_counts_match_eq8(opt, M):
    n, L, B, I, S = 2, 1, 4, 6, 64
    X = RNG.uniform(0, np.pi, (20, n)); y = np.where(RNG.random(20) > 0.5, 1, -1)
    m = VQC(n, L, opt, S=S, M=M, seed=3).fit(X, y, I, B)
    P = n_params(n, L)
    Ieff = m.nfev if opt == 'cobyla' else I
    expected = an.n_circ(opt, Ieff, P, B, M)
    assert m.ex.n_circuits == expected
    assert m.ex.n_shots == S * expected
    assert len(m.ex.trace) == Ieff and all(t == an.n_it(opt, P, B, M) for t in m.ex.trace)
    if opt == 'cobyla':
        assert m.nfev <= I


def test_kernel_counts():
    X = RNG.uniform(0, np.pi, (9, 2)); y = np.array([1, -1] * 4 + [1])
    q = QKernel(2, S=64, seed=0).fit(X, y)
    assert q.n_circuits == an.n_circ_kernel(9, 0)
    q.accuracy(X[:3], y[:3])
    assert q.n_circuits == an.n_circ_kernel(9, 3)


def test_gate_counts():
    assert gate_counts(4, 2) == (4 + 16, 8, 1 + 2 * (2 + 4))
    assert gate_counts(2, 3)[1] == 3


# ---------------- DES ----------------
def _det(**kw):
    base = dict(t_shot=2e-6, S=100, b=8, t_lat=0.05, lat_cv=0.0, queue_mean=0.0, workers=1,
                mode='blocking', t_cl=0.01, cl_cv=0.0, t_load=0.0, seed=0)
    base.update(kw)
    return DESConfig(**base)


@pytest.mark.parametrize('Nit,b', [(40, 8), (41, 8), (5, 1), (3, 32)])
def test_des_deterministic_blocking_reproduces_eq11(Nit, b):
    cfg = _det(b=b)
    I = 7
    r = simulate([Nit] * I, cfg)
    eq11 = an.t_train_batched(I, Nit, cfg.S, cfg.t_shot, b, cfg.t_lat, cfg.t_cl)
    assert r.total == pytest.approx(eq11, rel=1e-12)
    assert r.n_jobs == I * math.ceil(Nit / b) and r.n_circuits == I * Nit


def test_des_async_parallel_hand_computed():
    # 4 jobs of 8 circuits per barrier, 2 workers, all submitted at once:
    # barrier time = t_lat/2 + 2 * job + t_lat/2 + t_cl
    cfg = _det(mode='async', workers=2, b=8)
    job = 8 * cfg.S * cfg.t_shot
    r = simulate([32] * 3, cfg)
    assert r.total == pytest.approx(3 * (cfg.t_lat + 2 * job + cfg.t_cl), rel=1e-12)


def test_des_barriers_are_respected():
    # infinite workers, async: barrier time is bounded below by latency + one job + t_cl,
    # so dependent iterations never overlap even with unlimited parallel resources
    cfg = _det(mode='async', workers=10 ** 6, b=1)
    r = simulate([50] * 4, cfg)
    assert r.total == pytest.approx(4 * (cfg.t_lat + cfg.S * cfg.t_shot + cfg.t_cl), rel=1e-12)


def test_des_session_pays_queue_once():
    cfg = _det(queue_mean=1.0, session=True, seed=5)
    r = simulate([16] * 5, cfg)
    cfg2 = _det(queue_mean=1.0, session=False, seed=5)
    r2 = simulate([16] * 5, cfg2)
    assert r.queue_wait < r2.queue_wait
    assert r.n_jobs == r2.n_jobs == 10


def test_des_stochastic_reproducible():
    cfg = DESConfig(t_shot=2e-6, S=256, b=4, t_lat=0.1, lat_cv=0.3, queue_mean=0.2, t_cl=0.01, t_load=5e-4, seed=11)
    a = simulate([30] * 10, cfg).total; b = simulate([30] * 10, cfg).total
    assert a == b


# ---------------- metrics ----------------
def test_holm_known_values():
    p = [0.01, 0.04, 0.03, 0.005]
    assert np.allclose(holm(p), [0.03, 0.06, 0.06, 0.02])


def test_psi_power_law():
    # E = C^-0.5  => Psi = 0.5
    assert psi_hat(10 ** -0.5, 100 ** -0.5, 10, 100) == pytest.approx(0.5)


def test_rqc_identity_and_units():
    assert r_qc(0.9, 2.0, 0.9, 2.0) == pytest.approx(1.0)
    # invariant to the cost unit if both costs are in the same unit
    assert r_qc(0.8, 2.0, 0.9, 4.0) == pytest.approx(r_qc(0.8, 2000.0, 0.9, 4000.0))


def test_paired_and_ci():
    a = np.arange(10) + 0.5; b = np.arange(10.0)
    out = paired_test(a, b)
    assert out['mean_diff'] == pytest.approx(0.5) and out['r_rb'] == pytest.approx(1.0)
    m, sd, lo, hi = mean_ci(np.array([1.0, 2.0, 3.0]))
    assert m == 2 and lo < 2 < hi
    assert psi_sigma(0.1, 0.0, 0.05, 0.0, 1, 0, 10, 0) == pytest.approx(0.0)
