# Stage 1 — Manuscript analysis and experiment mapping

Source: `reports/source_manuscript.tex` (FGCS version, equation numbers as compiled).

## 1. Elements preserved from the manuscript

| Element | Manuscript location | Definition used in code (unchanged) |
|---|---|---|
| Five-axis taxonomy (A1 role, A2 optimiser, A3 encoding, A4 architecture, A5 hardware coupling) | §3, Fig. 2, Tables 1–2 | Experiment factors are tagged by axis (A1: VQA vs QKM; A2: PS/SPSA/COBYLA; A3: angle encoding; A4: layers L, ring CNOT; A5: noise, readout, latency, batching) |
| Error-free proxy | Eq. (5) | `F = (1-eps)^G` |
| Shot variance | Eqs. (6)–(7) | `Var = sigma^2/S`; parameter-shift bound `||O||^2/(2S)` |
| Circuit and shot counts | Eq. (8) | `N_circ = I·B·M·(N_grad + N_fwd)`, `N_shot = S·N_circ` |
| Simple training time | Eq. (9) | `T = N_shot·t_shot + N_circ·t_ovh` |
| Batched training time | Eq. (11) | `T = I·[N_it·S·t_shot + ceil(N_it/b)·t_sub + t_cl]`, `N_it = B·M·(N_grad+N_fwd)` |
| Classical co-processing | §6.1 | `t_cl` per iteration, on the critical path |
| Workflow parallelism | §6.2, Table 4 | PS: `(2P+N_fwd)BM` independent circuits per barrier; SPSA: `(2+N_fwd)BM`; gradient-free: `BM` per evaluation; QKM: single barrier, `N(N-1)/2 + N·N_test` |
| Global depolarising relation | Eq. (13) | used only as a reference check, not as the noise model |
| Matched-budget accuracy, performance–cost curve | Eq. (12), §7.3.2 | `A*(C0) = max_{κ: C(κ) ≤ C0} Ā(κ)`, with κ selected on validation data and reported on test data (§7.3.2 text) |
| Cost-normalised ratio | Eq. (14), uncertainty Eq. (15) | `R_QC = (A_Q/C_Q)/(A_C/C_C)` |
| Scaling elasticity | Eq. (16), uncertainty Eq. (17) | `Psi = -Δln E / Δln C` between consecutive scale points |
| Reporting conditions for Psi | §7.4.2 | (a) monotone cost, (b) `|Δln C| > 2σ`, (c) E well above 0, (d) report σ |

## 2. Experiment-to-manuscript mapping

| Experiment | Research question | Manuscript section / equation | Contribution (§1.3) | Evidence type |
|---|---|---|---|---|
| E1a: circuit and shot counts | RQ1 | Eq. (8), Table 4 | (iii) | Analytical vs. instrumented counters in the executed training code |
| E1b: execution time | RQ1 | Eqs. (9), (11), §6.1 | (iii) | Analytical vs. discrete-event simulation (independent event implementation) |
| E2: batching, latency, workers, queueing, sessions | RQ2 | Eq. (11), §6.1–6.3 | (iii) systems implications | Discrete-event simulation |
| E2b: workflow comparison | RQ3 | §6.2, Table 4 | (iii) | Discrete-event simulation using workload traces from executed optimisers |
| E3: noise-aware ML | RQ4 | Eqs. (5)–(7), §4, §5 | (ii), (iii) | Simulated circuits (exact state vector / density matrix + binomial shot sampling); host-measured classical baselines |
| E4: matched-budget benchmarking | RQ5 (primary measure) | Eq. (12), §7.3.2 | (iv) | Validation-selected configurations, test accuracy; modelled hybrid time vs. measured host time |
| E5: R_QC and Psi_R | RQ5 | Eqs. (14)–(17), §7.4 | (v) | Computed from E3/E4 raw outputs; bootstrap and perturbation analyses |

## 3. Inconsistencies and ambiguities found (reported before any change)

None of these requires changing a manuscript equation; each is resolved by an explicit implementation convention, recorded in `configs/`.

1. **Iteration for COBYLA (Eq. 8, Table 4).** The table gives "BM per cost evaluation" and "optimiser-dependent" totals, but Eq. (8) needs a per-iteration count. *Convention:* for COBYLA one iteration = one objective evaluation, so `N_grad + N_fwd = 1`, and `I` = number of evaluations actually performed (`nfev`). An *a priori* estimate must use the budget `maxiter`; COBYLA can stop early, so a priori estimates are upper bounds. E1 reports both.
2. **SPSA forward circuit.** Table 4 lists `(2+N_fwd)`. SPSA uses loss values at θ±cΔ directly, so a non-linear loss needs no unshifted circuit. *Convention:* `N_fwd = 0` for SPSA unless training-loss monitoring is switched on.
3. **Kernel diagonal under noise.** `N(N-1)/2` assumes `k(x,x)=1`, true for pure states. Under noise, a fidelity-test estimate of `k(x,x)` is below 1 and the diagonal must be estimated (N extra circuits) or fixed to 1. *Convention:* the diagonal is fixed to 1 (as in Eq. 8's count); this is stated as an approximation for noisy runs.
4. **Eq. (11) scope.** Eq. (11) assumes serial execution on one device, blocking (one-job-at-a-time) submission, jobs that do not span iteration barriers, and `t_sub` independent of `b`. It makes no prediction for several workers or asynchronous submission. *Convention:* E1 compares Eq. (11) with DES in the blocking, single-worker mode; E2 measures departures under the other modes. No new analytical formula for parallel workers is presented as a manuscript result.
5. **Meaning of `t_shot`.** The manuscript defines `t_shot` as circuit duration plus reset and readout but gives no gate-level model. *Convention:* `t_shot = t_reset + t_readout + Σ gate durations` per compiled circuit (values in `configs/device.json`); the analytical model uses the same mean `t_shot` per circuit.
6. **`M` measurement settings.** Eq. (8) treats `M` abstractly. *Convention:* the classifier measures one observable (`M = 1`); E1 also exercises `M ∈ {1,2,4}` by appending basis-change rotations, which changes only counts and time.
7. **Readout error and Eq. (13).** Eq. (13) concerns global depolarising noise. Symmetric readout error with flip probability `r` rescales a single-qubit ⟨Z⟩ by `(1-2r)`; this is implemented exactly and verified in unit tests, separate from Eq. (13).
8. **Matched-budget selection.** Eq. (12) maximises mean accuracy; §7.3.2 says κ should be selected on validation data. *Convention:* selection on validation accuracy; reported value is the test accuracy of the selected κ.
9. **Two-qubit depolarising parameter.** "Two-qubit depolarising error p" is ambiguous between the probability of a non-identity Pauli error and the depolarising-channel parameter. *Convention:* ρ → (1−p)ρ + (p/15)Σ_{P≠II} PρP after every CNOT, i.e. p is the probability of a non-identity two-qubit Pauli error.

## 4. Environment constraints (affecting all stages)

- PennyLane, Qiskit/Aer and SimPy are not installed, and package installation is blocked (no network). The quantum simulator (exact state vector and exact density matrix in NumPy) and the discrete-event engine (heap-based) are implemented from scratch.
- No GPU; 2 CPU cores; 7 GB RAM.
- Fashion-MNIST cannot be downloaded. The scikit-learn bundled **Digits** dataset (8×8 images), binary subset 3 vs 8, is used as the image-data substitute and is labelled as such everywhere.
