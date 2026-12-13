# Scientific assumptions and limitations

This document describes what the code actually implements. Where a value is assumed rather than measured, it says so.

**Headline: no physical quantum hardware was used.** Every "quantum" result is a classical NumPy simulation. Every execution time of a quantum workload is the output of a discrete-event model driven by assumed parameters. No quantum advantage is claimed or implied.

## 1. Quantum simulation (`src/hqcml/simulator.py`, `circuits.py`, `kernel.py`)

### 1.1 Methods
| Aspect | Implementation |
|---|---|
| Method | Exact batched simulation: a **state vector** for noiseless and readout-only runs, and a **density matrix** when gate noise is present. Feasible at n ≤ 4 with gate noise and n ≤ 8 with readout noise only. |
| Circuit (VQC) | Angle encoding RY(x_j), then L layers of [RY(θ)·RZ(θ) on every qubit, then a CNOT ring]; P = 2nL. The prediction is ⟨Z⟩ on qubit 0, with the sign as the class. |
| Circuit (kernel) | Fidelity kernel k(x, x′) = abs(⟨ψ(x′)\|ψ(x)⟩)², estimated as the probability of the all-zero outcome after U(x) followed by U(x′)†. The encoding is one RY layer plus a CNOT ring. The Gram diagonal is set to 1, even under noise. |
| Shots | Binomial sampling with S shots per circuit; expectation values are estimated from the counts. The variance matches (1−e²)/S (audit a01). |
| Noise | After every CNOT, a two-qubit depolarising channel ρ ↦ (1−p₂)ρ + p₂/15 · Σ_{P≠II} PρP, followed by symmetric readout flips with probability r. |
| Correctness checks | Unit tests (66 in total in `tests/`). An independent full-unitary reference agrees to 8.9 × 10⁻¹⁶ in 36 VQC cases, and to 4.4 × 10⁻¹⁶ for kernel fidelity (`audit/outputs/a01_*`). |

### 1.2 Gate-error parameter
p₂ is the **total probability of a non-identity two-qubit Pauli error**. For a two-qubit depolarising channel parameterised this way, the average gate infidelity is 4p₂/5.

A device's quoted average CZ error therefore corresponds to p₂ ≈ 1.25 times that error. This holds only if the device error is depolarising, which real errors generally are not. The reference value `p2_reference = 2.848e-3` in `configs/device.json` is IBM's median CZ error as compiled in a secondary source. It is used only to place the p₂ sweep {0, 0.001, 0.005, 0.01} in context.

### 1.3 Simplifications relative to hardware
- **Not modelled:**
  - single-qubit gate errors;
  - amplitude damping and dephasing during idle time;
  - coherent over-rotations;
  - crosstalk;
  - leakage;
  - drift;
  - qubit-connectivity constraints and transpilation;
  - mid-circuit effects.
- **Noise model coverage:** the noise model is identical for every CNOT.
- **Width sweep:** n = 6 and 8 use readout noise only, because a density matrix at that size exceeded the compute budget.

## 2. Discrete-event simulation (`src/hqcml/des.py`)

### 2.1 What the DES models
| Aspect | Model |
|---|---|
| Workload | A list of circuits per synchronisation barrier. Taken from **one executed training run per workflow** (WBCD, seed 0) or from analytical counts. Trace variability between runs is not modelled; it is zero by construction for PS and SPSA. |
| Submission | **Blocking:** the next job is submitted only after the previous one returns. **Async:** all jobs of a barrier are submitted at once. Batches never span barriers. |
| Latency | Lognormal with mean t_lat and CV 0.25, split equally between uplink and downlink. |
| Queueing | Exponential background delay per job with mean q. **Exogenous:** other tenants are not simulated. |
| Session | The queueing delay is paid **once per run**; afterwards all W workers are available to the run. This is an idealisation, not a model of a specific provider's single-backend session. |
| Workers | W identical workers with a FIFO queue. |
| Execution | A job of n_c circuits occupies a worker for n_c·(S·t_shot + t_load). |
| t_shot | Computed from gate counts: t_reset + t_readout + g₁·t_1q + g₂·t_2q. The DES uses the **mean over the M measurement settings** (settings 1 and 2 add a basis-change gate); the analytical model uses setting 0. The difference is at most 0.79%. |
| t_load | 0.5 ms per circuit (sensitivity range 0–2 ms). It stands for loading, compilation, parameter binding and data transfer together; **these are not modelled separately.** |
| Classical time | Gaussian with mean t_cl (5 ms in E1; see the configs) and CV 0.1, truncated at 0. |
| Inference | **Not simulated.** Validation and test inference circuits are only counted (Table 12). |

### 2.2 Internal consistency, not validation
With all stochastic terms off and t_load = 0, the DES reproduces the closed-form batched model Eq. (3) to 10⁻¹³. With t_load on, the difference is exactly I·N_it·t_load.

The reported "error of Eq. (3)" (25.7% mean at 10 ms) is therefore the share of the **assumed** load time, and the extended Eq. (4) agrees with the DES by construction. These comparisons are internal consistency checks between two models that share assumptions. **They are not empirical validation against real quantum infrastructure, which this project has not performed.**

## 3. Hardware timing assumptions (`configs/device.json`)
| Parameter | Value | Provenance |
|---|---|---|
| t_2q | 68 ns | Median CZ gate time of IBM `ibm_fez` as of 4 July 2024, **as compiled in a secondary source**: M. AbuGhanem, arXiv:2410.00916v1, Table 4 caption; published in *J. Supercomput.* 81:687 (2025). This is **not a measurement made by this project.** (The `_note` field in `device.json` refers to it by the old manuscript reference label "r88" and says "accessed"; the value itself is unchanged.) |
| t_1q | 36 ns | assumed |
| t_reset, t_readout | 1 µs each | assumed |
| t_load | 0.5 ms | assumed |
| latency CV, classical CV | 0.25, 0.10 | assumed |
| latency, queueing, b, W | grid values | experimental factors, not device claims |

**Transferability.** The values are plausible orders of magnitude for superconducting devices. Gate times, reset times and especially job-level overheads vary by device, provider and date. The absolute modelled times therefore do not transfer to other devices. The relative conclusions are qualified in E2-S: batching and sessions are stable over the grid, but the best strategy for SPSA depends on latency.

## 4. Experimental methodology
| Aspect | Implementation and limitation |
|---|---|
| Datasets | Three small binary tasks: WBCD (569 samples), Wine class 0 vs rest (178), Digits 3 vs 8 (357). All features are reduced to n = 4 PCA components for the quantum models. Results do not generalise to large or high-dimensional data. Digits replaced a Fashion-MNIST subset planned earlier, which was never run. |
| Splits | Stratified 60/20/20 per seed; all preprocessing is fitted on the training split only (unit-tested). **No cross-validation.** Selection uses the single validation split. |
| Hyperparameters | VQC: from a pilot on WBCD validation data (seeds 900–902); the SPSA gain lies at the edge of the pilot grid. Classical: 4 candidates per model, chosen on validation. Symmetric tuning (v3) gives each VQC optimiser 4 candidates per seed. |
| QKM training size | At most 120 training points, sampled stratified (all 106 for Wine). |
| Seeds | 20 at the baseline condition, 10 elsewhere. With 5 seeds a two-sided exact Wilcoxon test cannot reach p < 0.05. Kernel-vs-classical significance is unstable under 10-seed subsampling (7–68% of subsets). |
| Statistical tests | Paired two-sided Wilcoxon signed-rank (primary): exact without ties or zeros, otherwise the normal approximation with zeros dropped. Paired t-test as a sensitivity analysis; d_z and rank-biserial r as effect sizes. |
| Multiple comparisons | Holm within pre-specified families. **RQ3 primary family = the 12 comparisons with the validation-selected classical model.** The other 36 form a secondary family; symmetric tuning = 9; E2 key comparison = 24; sensitivity = 252; E4 = 30; sweeps = 162. The kernel conclusion on WBCD and Wine is borderline: Holm p = 0.045 and 0.042 in the primary family, 0.593 and 0.337 in the family of 48. |
| Intervals | **BCa bootstrap** of the mean over seeds (100,000 resamples). Bounded within the observed range. Approximate at n = 10–20. Percentile and t-intervals are kept in the processed files. Modelled times use t-intervals. |
| Evaluation noise | Test accuracy is itself shot-sampled. Re-evaluating identical parameters changed it by 0.015 on average. |
| COBYLA | SciPy's PRIMA COBYLA raises maxfun to P+2 when the budget is smaller (over-run), and stops when the trust-region radius reaches its lower bound (under-run). Counts are reported a posteriori. The E1 MAPE of 10.2% uses the **a-priori (nominal) count as denominator**; with the executed count as denominator it is 6.4%. |
| COBYLA checkpoints | Checkpoint k is the **k-th trial point**, not the best point so far. For L = 1, COBYLA stopped early in every seed, so checkpoint 75 exists for only 3–6 of 10 seeds and checkpoint 100 for none. E4 uses only configurations present for all seeds (3 excluded; no Table 13 selection changed). |
| Classical vs quantum cost | Classical costs are host-measured CPU seconds; quantum costs are shots or modelled QPU time. They are kept on separate axes. |

## 5. Verification coverage (do not over-read)
- An independent audit (`audit/scripts/a01`–`a05`, written separately from the analysis code) recomputed **196 of the 350 registered manuscript values**. That covers 161 of the 213 numbers cited in the text and every number in the abstract. It found **0 value discrepancies**.
- The other numbers are **pipeline-generated, not independently recomputed** (`audit/traceability/result_traceability_matrix.csv`).
- The audit was performed by the same AI system that wrote the pipeline. It is not an independent human replication.
- Experiment re-execution for this release was partial (see `FINAL_GITHUB_READINESS_REPORT.md` §C). The full E3 experiment was not re-executed.
