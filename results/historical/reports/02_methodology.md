# Methodology of the simulation-based experimental study

This document describes what was built and how it was run. Every result reported in
`reports/04_results_section.tex` and `reports/05_stage_reports.md` comes from the
scripts and raw files named here.

## 1. Evidence types and labels

| Label | Meaning | Where it appears |
|---|---|---|
| **Analytical** | Value of a manuscript equation (Eqs. 5, 8, 9, 11, 12, 14–17), implemented unchanged in `src/hqcml/analytic.py` and `metrics.py` | E1, E5 |
| **Counted** | Circuits and shots counted by the instrumented executor while the optimiser actually ran | E1a, E3, E4 |
| **Simulated circuit** | Exact state-vector or density-matrix simulation with binomial shot sampling (`simulator.py`, `circuits.py`) | E3–E5 accuracy |
| **DES (modelled time)** | Output of the discrete-event simulator (`des.py`) under **assumed** device timings (`configs/device.json`) | E1b, E2, E4 and E5 cost |
| **Simulated QPU execution time** | Counted shots × t_shot computed from gate counts and assumed gate, reset and readout durations | E4, E5 |
| **Host-measured** | Wall-clock time measured on the 2-core host with `time.perf_counter` (classical fits, circuit simulation, classical updates) | E3–E5 |

**No experiment ran on a quantum processor.** Host time spent simulating circuits is not QPU time and is never presented as such.

## 2. Simulator

- **Back-ends.**
  - State vector: an array of shape (K, 2^n). One call simulates K circuits, each with its own angles.
  - Density matrix: an array of shape (K, d, d).
  - Qubit 0 is the most significant bit.
- **Gates.**
  - RY, RZ and RX are applied by einsum on the target axis.
  - CNOT is applied as an index permutation.
- **Noise.**
  - Two-qubit depolarising channel after every CNOT: ρ → (1−p)ρ + (p/15) Σ_{P≠II} PρP. It is implemented through the identity Σ_P PρP = 4 Tr₁₂ρ ⊗ I. Here p₂ is the probability of a non-identity Pauli error (mapping report, ambiguity 9).
  - Symmetric readout error r rescales ⟨Z⟩ by (1−2r). For the kernel, the probability of reading all-zeros is computed exactly from the Hamming weight.
- **Shots.** The estimate of a ±1 observable from S shots is binomial.
- **Verification.** 44 unit tests in `tests/test_core.py`; see the Stage 3 report.

## 3. Models

- **VQC.**
  - Encoding: RY(x_j) on qubit j, with features scaled to [0, π].
  - Ansatz: L layers of RY and RZ on every qubit, followed by a ring of CNOTs. P = 2nL.
  - Output: ⟨Z₀⟩. Prediction: sign. Loss: MSE.
  - Labels are ±1.
- **Optimisers.**
  - Parameter shift + Adam: 2P+1 circuits per sample, including the forward circuit for the chain rule.
  - SPSA: 2 circuits per sample, gains a_k = a/(k+A)^0.602 for k = 1, 2, …, with A = 0.1·I, and c_k = c/k^0.101.
  - COBYLA (SciPy): one objective evaluation on a fixed mini-batch per "iteration".
- **QKM.**
  - Fidelity kernel by compute–uncompute, using an [RY + CNOT ring] feature map.
  - The Gram diagonal is fixed to 1.
  - N_train is capped at 120 points (a seeded random subsample of the training split).
  - SVC C ∈ {0.1, 1, 10, 100} is selected on validation data.
- **Classical baselines.**
  - LR, RBF-SVM, RF and GB, with 4 candidates each, selected on validation.
  - Each is trained on (a) the same PCA-n features as the quantum models and (b) all standardised features.
- **Hyperparameters of the quantum optimisers.** These were chosen in a pilot on WBCD (seeds 900–902, validation accuracy only) and fixed for every dataset. This tuning protocol is **not symmetric** with the classical models, which are tuned per seed and dataset; see the threats-to-validity document.

## 4. Data

| Dataset | Source | Task | Note |
|---|---|---|---|
| WBCD | scikit-learn | malignant vs benign | 569 samples, 30 features |
| Wine | scikit-learn | class 0 vs rest | 178 samples, 13 features |
| Digits 3 vs 8 | scikit-learn Digits | 3 vs 8 | **Substitute for Fashion-MNIST**, which could not be downloaded offline |

- **Splits.** Stratified 60/20/20 train/validation/test, a new split per seed, shared by every model within a seed.
- **Preprocessing.** StandardScaler → PCA(n) → MinMax to [0, π], fitted on the training split only. Validation and test values are clipped.
- **Test data** are used only to evaluate a model after it has been selected.

## 5. Discrete-event simulator

The DES is a heap-ordered event list (`des.py`). It is written independently of Eq. 11 and does not call any analytical function.

1. **Barrier and jobs.** Each synchronisation barrier of the workload trace is split into jobs of at most b circuits.
2. **Submission.**
   - Blocking: the next job is submitted only after the previous one returns.
   - Async: all jobs of a barrier are submitted at once.
3. **Network latency.** Uplink and downlink, together lognormal with mean t_lat and CV 0.25.
4. **Queueing.**
   - Background queueing is exponential with mean q.
   - With a session, it is paid only once per run.
   - A job also waits FIFO for one of W identical workers.
5. **Execution.** A job takes n_c·(S·t_shot + t_load), where t_load = 0.5 ms per circuit (assumed).
6. **Barrier completion.** The barrier completes when every job has returned. Classical processing (mean t_cl, CV 0.1) then runs before the next barrier, so dependent iterations never overlap.

With the stochastic terms and t_load switched off, the DES reproduces Eq. 11 to machine precision (unit test and Experiment 1 ablation). That agreement is a correctness check of both implementations. It was **not** built in, because the DES never evaluates Eq. 11.

## 6. Device timing assumptions (`configs/device.json`)

| Parameter | Value | Provenance |
|---|---|---|
| t_2q | 68 ns | manuscript Table 3 (ibm_fez median CZ duration) |
| t_1q | 36 ns | assumed |
| t_reset | 1 µs | assumed |
| t_readout | 1 µs | assumed |
| t_load | 0.5 ms per circuit | assumed |

- t_shot = t_reset + t_readout + Σ gate durations, with gates executed serially (conservative).
- Latency, queue and worker values are experimental factors, not device claims.

## 7. Statistics

- **Seeds.** 20 for the baseline condition and the key DES comparisons; 10 otherwise.
- **Summaries.** Mean, SD and 95% t-interval.
- **Accuracy comparisons.** Paired by seed, since every seed shares one split.
  - Tests: Wilcoxon signed-rank (two-sided) and paired t.
  - Effect sizes: Cohen's d_z and rank-biserial r.
- **DES strategy comparisons.** The random streams are not common across strategies, so these use Mann–Whitney U with rank-biserial r and Cohen's d.
- **Multiple comparisons.** Holm correction within each family of tests.
- **Indicators.**
  - Eq. 15 and Eq. 17 analytical uncertainties use standard errors of seed means.
  - Bootstrap intervals use 2,000 resamples over seeds.
- **Ψ_R reporting conditions.** Implemented as stated in §7.4.2: (a) monotone cost, (b) |Δln C| > 2σ_ΔlnC, (c) E above its SE.

## 8. Reproducing

```
python -m pytest tests -q
python experiments/pilot.py
python experiments/exp1_validation.py && python experiments/exp1_ablation.py && python experiments/analyse_exp1.py
python experiments/exp2_systems.py && python experiments/analyse_exp2.py
python experiments/exp3_ml.py && python experiments/analyse_exp3.py
python experiments/exp4_exp5.py
python experiments/make_figures.py
python experiments/audit.py
```
