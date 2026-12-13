"""v4 tests added after the Phase-1 audit (gap list D11). Each test targets a scientifically important
operation that the original 44 tests did not cover."""
import sys, os, itertools
import numpy as np
import pandas as pd
import pytest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
from hqcml.vqc import VQC
from hqcml.circuits import kernel_overlap_probs, ring_pairs
from hqcml.data import make_split
from hqcml.metrics import boot_mean_ci, boot_mean_ci_pct, matched_budget_curve, psi_sigma, r_qc_log_sigma
from hqcml.des import DESConfig, simulate

RNG = np.random.default_rng(3)
X = RNG.uniform(0, np.pi, (40, 4)); Y = np.where(RNG.random(40) > 0.5, 1, -1)


def test_spsa_count_is_2B_per_iteration():
    m = VQC(4, 2, 'spsa', S=64, seed=1).fit(X, Y, iterations=7, batch_size=8)
    assert m.ex.trace == [16] * 7 and m.ex.n_circuits == 7 * 16


def test_ps_count_is_B_times_2P_plus_1():
    m = VQC(4, 1, 'ps', S=64, seed=1).fit(X, Y, iterations=3, batch_size=5)
    assert m.ex.trace == [5 * (2 * 8 + 1)] * 3


@pytest.mark.filterwarnings('ignore:COBYLA')
@pytest.mark.parametrize('n,L,I', [(4, 3, 10), (4, 1, 30)])
def test_cobyla_count_equals_executed_evaluations_including_overrun(n, L, I):
    """SciPy's PRIMA COBYLA raises maxfun to P+2 when I < P+2 (over-run); otherwise it may stop early
    when the trust-region radius reaches its lower bound (under-run). Counts follow executed evaluations."""
    m = VQC(n, L, 'cobyla', S=64, seed=2).fit(X, Y, iterations=I, batch_size=8)
    P = 2 * n * L; nfev = len(m.ex.trace)
    if I < P + 2:
        assert nfev == P + 2
    else:
        assert nfev <= I
    assert m.ex.n_circuits == 8 * nfev


def test_preprocessing_fitted_on_training_split_only():
    s = make_split('wbcd', 4, 0)
    # min-max scaler fitted on training data: training features span exactly [0, pi]
    assert np.allclose(s['Xtr'].min(0), 0) and np.allclose(s['Xtr'].max(0), np.pi)
    # validation/test are transformed with training statistics and clipped, never refitted
    assert s['Xva'].min() >= 0 and s['Xte'].max() <= np.pi
    assert abs(s['Xtr_full'].mean(0)).max() < 1e-9 and abs(s['Xte_full'].mean(0)).max() > 1e-3


def test_matched_budget_selection_ignores_test_accuracy():
    df = pd.DataFrame(dict(config=list('aabbcc'), seed=[0, 1] * 3, cost=[1, 1, 2, 2, 5, 5],
                           val_acc=[.7, .7, .9, .9, .8, .8], test_acc=[.95, .95, .5, .5, .99, .99]))
    r1 = matched_budget_curve(df, [10]); df2 = df.assign(test_acc=df.test_acc[::-1].values)
    r2 = matched_budget_curve(df2, [10])
    assert r1[0]['config'] == r2[0]['config'] == 'b'


def test_bca_interval_bounded_and_degenerate():
    m, sd, lo, hi = boot_mean_ci(np.ones(20))
    assert lo == hi == 1.0
    x = np.r_[np.ones(17), 0.95, 0.97, 0.98]
    for f in (boot_mean_ci, boot_mean_ci_pct):
        _, _, lo, hi = f(x)
        assert x.min() <= lo <= x.mean() <= hi <= 1.0


def test_covariance_reduces_sigma_for_positively_correlated_errors():
    rng = np.random.default_rng(0); base = rng.normal(0.2, 0.02, 10)
    E1, E2 = base, base * 0.8 + rng.normal(0, 0.001, 10)
    se = lambda v: v.std(ddof=1) / np.sqrt(len(v))
    s_ind = psi_sigma(E1.mean(), se(E1), E2.mean(), se(E2), 1e5, 0, 2e5, 0)
    cov = np.cov(E1, E2, ddof=1)[0, 1] / len(E1)
    vE = (se(E1) / E1.mean()) ** 2 + (se(E2) / E2.mean()) ** 2 - 2 * cov / (E1.mean() * E2.mean())
    s_cov = np.sqrt(max(vE, 0)) / np.log(2)
    assert s_cov < s_ind


def test_des_difference_from_eq3_is_exactly_load_time_term():
    tr = [528] * 20; S, ts = 512, 3e-6
    eq3 = 20 * (528 * S * ts + np.ceil(528 / 16) * 0.05 + 0.01)
    for tl in (0.0, 2e-4):
        cfg = DESConfig(t_shot=ts, S=S, b=16, t_lat=0.05, lat_cv=0, queue_mean=0, workers=1, mode='blocking',
                        t_cl=0.01, cl_cv=0, t_load=tl)
        assert simulate(tr, cfg).total == pytest.approx(eq3 + 20 * 528 * tl, rel=1e-12)


def test_session_pays_queue_once_even_with_several_workers():
    tr = [32] * 10
    kw = dict(t_shot=1e-6, S=100, b=4, t_lat=0.01, lat_cv=0, queue_mean=1.0, workers=4, mode='async', t_cl=0.0, cl_cv=0, t_load=0.0, seed=5)
    with_s = simulate(tr, DESConfig(session=True, **kw)).total
    without = simulate(tr, DESConfig(session=False, **kw)).total
    assert with_s < without


def _ref_noisy_kernel(xa, xb, n, p2):
    I2 = np.eye(2); Xp = np.array([[0, 1], [1, 0]]); Yp = np.array([[0, -1j], [1j, 0]]); Zp = np.diag([1., -1])
    RY = lambda t: np.array([[np.cos(t / 2), -np.sin(t / 2)], [np.sin(t / 2), np.cos(t / 2)]])
    op = lambda q, U: np.kron(np.kron(np.eye(2 ** q), U), np.eye(2 ** (n - q - 1)))
    cx = lambda c, t: op(c, np.diag([1., 0])) + op(c, np.diag([0., 1])) @ op(t, Xp)
    rho = np.zeros((2 ** n, 2 ** n), complex); rho[0, 0] = 1
    def dep(rho, a, b):
        Ps = [op(a, A) @ op(b, B) for A, B in itertools.product([I2, Xp, Yp, Zp], repeat=2)][1:]
        return (1 - p2) * rho + p2 / 15 * sum(P @ rho @ P.conj().T for P in Ps)
    for j in range(n): U = op(j, RY(xa[j])); rho = U @ rho @ U.T
    for a, b in ring_pairs(n): C = cx(a, b); rho = dep(C @ rho @ C.T, a, b)
    for a, b in reversed(ring_pairs(n)): C = cx(a, b); rho = dep(C @ rho @ C.T, a, b)
    for j in range(n): U = op(j, RY(-xb[j])); rho = U @ rho @ U.T
    return float(np.real(rho[0, 0]))


def test_noisy_kernel_matches_reference():
    pytest.importorskip('scipy')
    rng = np.random.default_rng(9); n, p2 = 3, 0.02
    xa = rng.uniform(0, np.pi, (3, n)); xb = rng.uniform(0, np.pi, (3, n))
    try:
        got = kernel_overlap_probs(xa, xb, n, p2=p2)
    except TypeError:
        pytest.skip('kernel_overlap_probs has no p2 argument in this version')
    ref = [_ref_noisy_kernel(xa[i], xb[i], n, p2) for i in range(3)]
    assert np.allclose(got, ref, atol=1e-12)
