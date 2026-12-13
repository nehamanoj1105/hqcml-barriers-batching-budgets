"""Phase-1 audit: independent reference check of the hqcml simulator.
Builds full 2^n x 2^n unitaries with np.kron (no shared code beyond importing the functions under test)."""
from pathlib import Path
REPO = Path(__file__).resolve().parents[2]   # repository root (portable)
import os as _os
AUDIT_OUT = Path(_os.environ.get('HQCML_AUDIT_OUT', REPO / 'audit' / 'outputs'))  # override to avoid overwriting supplied outputs
AUDIT_OUT.mkdir(parents=True, exist_ok=True)

import sys, json, itertools, numpy as np
sys.path.insert(0, str(REPO / 'src'))
from hqcml.circuits import simulate_expectations, kernel_overlap_probs, ring_pairs, sample_shots
from hqcml.simulator import DensityMatrix
I2 = np.eye(2); X = np.array([[0, 1], [1, 0]]); Y = np.array([[0, -1j], [1j, 0]]); Z = np.diag([1., -1])
def RY(t): return np.array([[np.cos(t/2), -np.sin(t/2)], [np.sin(t/2), np.cos(t/2)]])
def RZ(t): return np.diag([np.exp(-0.5j*t), np.exp(0.5j*t)])
def op1(n, q, U):  # qubit 0 = most significant
    return np.kron(np.kron(np.eye(2**q), U), np.eye(2**(n-q-1)))
def cnot(n, c, t):
    P0 = np.diag([1., 0]); P1 = np.diag([0., 1])
    return op1(n, c, P0) + op1(n, c, P1) @ op1(n, t, X)
def paulis2(n, a, b):
    out = []
    for A, B in itertools.product([I2, X, Y, Z], repeat=2):
        out.append(op1(n, a, A) @ op1(n, b, B))
    return out  # first is identity
def ref_expect(x, th, n, L, p2, r):
    rho = np.zeros((2**n, 2**n), complex); rho[0, 0] = 1
    for j in range(n): U = op1(n, j, RY(x[j])); rho = U @ rho @ U.conj().T
    k = 0
    for _ in range(L):
        for j in range(n):
            U = op1(n, j, RZ(th[k+1]) @ RY(th[k])); rho = U @ rho @ U.conj().T; k += 2
        for a, b in ring_pairs(n):
            C = cnot(n, a, b); rho = C @ rho @ C.T
            if p2 > 0:
                Ps = paulis2(n, a, b)
                rho = (1-p2)*rho + p2/15*sum(P @ rho @ P.conj().T for P in Ps[1:])
    return (1-2*r) * np.real(np.trace(op1(n, 0, Z) @ rho))
def ref_kernel(xa, xb, n):
    def state(x):
        psi = np.zeros(2**n); psi[0] = 1
        for j in range(n): psi = op1(n, j, RY(x[j])) @ psi
        for a, b in ring_pairs(n): psi = cnot(n, a, b) @ psi
        return psi
    return abs(np.vdot(state(xb), state(xa)))**2
rng = np.random.default_rng(2026); res = {}
errs = []
for n in (2, 3, 4):
    for L in (1, 2, 3):
        for p2, r in [(0, 0), (0, 0.02), (0.01, 0), (0.005, 0.03)]:
            P = 2*n*L
            xs = rng.uniform(0, np.pi, (3, n)); ths = rng.uniform(-np.pi, np.pi, (3, P))
            got = simulate_expectations(xs, ths, n, L, p2, r)
            ref = [ref_expect(xs[i], ths[i], n, L, p2, r) for i in range(3)]
            errs.append(np.max(np.abs(got - ref)))
res['vqc_expectation_max_abs_err'] = float(max(errs)); res['vqc_cases'] = len(errs)
kerr = []
for n in (2, 3, 4):
    xa = rng.uniform(0, np.pi, (5, n)); xb = rng.uniform(0, np.pi, (5, n))
    kerr.append(np.max(np.abs(kernel_overlap_probs(xa, xb, n) - [ref_kernel(xa[i], xb[i], n) for i in range(5)])))
    kerr.append(np.max(np.abs(kernel_overlap_probs(xa, xa, n) - 1)))
res['kernel_fidelity_max_abs_err'] = float(max(kerr))
# density matrix properties after noisy circuit: trace 1, Hermitian, PSD
dm = DensityMatrix(4, 1); dm.rho[0] = np.eye(16)/16*0 + 0; dm.rho[0, 0, 0] = 1
from hqcml.simulator import ry_mats, cnot_perm
for q in range(4): dm.apply_1q(q, ry_mats(np.array([0.7+q])))
dm.apply_perm(cnot_perm(4, 0, 1)); dm.depolarize_2q(0, 1, 0.2)
R = dm.rho[0]; ev = np.linalg.eigvalsh((R+R.conj().T)/2)
res['dm_trace'] = float(np.real(np.trace(R))); res['dm_hermitian_err'] = float(np.max(np.abs(R-R.conj().T))); res['dm_min_eig'] = float(ev.min())
# shot sampler: unbiased, correct variance
e = np.full(200000, 0.3); s = sample_shots(e, 512, np.random.default_rng(1))
res['shot_mean'] = float(s.mean()); res['shot_var'] = float(s.var()); res['shot_var_expected'] = float((1-0.3**2)/512)
print(json.dumps(res, indent=1))
json.dump(res, open(AUDIT_OUT / 'a01_simulator_reference_check.json', 'w'), indent=1)
