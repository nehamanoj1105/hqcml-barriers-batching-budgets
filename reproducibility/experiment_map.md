# Experiment map (E1–E5)

Every experiment runs on a **NumPy circuit simulator and a discrete-event model**. No QPU is used.

**Provenance labels:**
- A: analytical
- I: instrumented (counted by the executor)
- S: simulated circuits with finite shots
- M: DES-modelled under *assumed* parameters
- H: host-measured CPU time

**Status of supplied outputs:** raw / processed / derived. No supplied output is illustrative or synthetic.

**Common to all E3-based experiments:**
- Datasets: WBCD (569 samples, 30 features), Wine (class 0 vs rest, 178 × 13), Digits 3 vs 8 (357 × 64). All are loaded from scikit-learn's bundled copies.
- Preprocessing, per seed:
  - stratified split, 60% train / 20% validation / 20% test;
  - StandardScaler, PCA(n) and min-max scaling to [0, π], all fitted on the training split only;
  - validation and test values clipped to [0, π].
- Circuit: angle encoding, then L layers of RY·RZ, then a CNOT ring; P = 2nL parameters.
- Noise:
  - two-qubit depolarising after every CNOT (p₂ = probability of a non-identity Pauli error);
  - symmetric readout flip r.
- Shots: binomial sampling with S shots per circuit.
- Execution command: always via `reproducibility/run_all.sh` (workspace copy). Single steps: `reproducibility/run_all.sh step:<script>`.

---

## E1: analytical resource model vs instrumented counts and vs DES time (RQ1)
| Item | Value |
|---|---|
| Research question | How accurately do analytical models estimate circuits, shots and execution time? |
| Hypothesis | Not formally stated in the manuscript. The paper expects exact counts for fixed-workload optimisers and tests that expectation. |
| Inputs | Random data in the training runs (`exp1_validation.py`); `configs/device.json`, `configs/optimisers.json` |
| Algorithms | VQC with parameter shift + Adam, SPSA, COBYLA; fidelity kernel; DES (blocking, b = 32, W = 1) |
| Grid | I ∈ {10, 25, 50}, P ∈ {4, 8, 12, 16}, B ∈ {8, 16, 32}, M ∈ {1, 2, 4}, S ∈ {128, 256, 512, 1024}; t_sub ∈ {10, 50, 100, 500} ms; t_cl = 5 ms |
| Seeds and repetitions | Counts: one executed run per grid point (432 per optimiser; 16 kernel runs). DES: 10 seeds per point (52,480 runs). |
| Statistics | Exact-match counts; MAPE of Eq. (3) and Eq. (4) against the DES (a-posteriori counts); ablation |
| Metrics | circuits, shots (I); time (A vs M) |
| Raw outputs | `results/raw/exp1_counts.csv`, `exp1_times.csv`, `exp1_eq9.csv` (`exp1_validation.py`); `exp1_ablation.csv` (`exp1_ablation.py`) |
| Processed | `exp1_*` summaries (`analyse_exp1.py`), `exp1_ablation_summary.csv`, `model_ext_*.csv` (`model_extensions_v2.py`) |
| Manuscript | Sec. 7.1; Tables 7 and 8; Figs. 3, 4 and 5 |
| Command | `reproducibility/run_all.sh step:exp1_validation`; `step:exp1_ablation` |
| Compute | `exp1_ablation`: 3 s (measured). `exp1_validation`: measured in the background reproduction (see `FINAL_GITHUB_READINESS_REPORT.md` §C). |
| Supplied status | raw (v1 run; byte-identical to `results/historical/raw_v1_original`); processed |
| Note | Eq. (3) vs DES is an **internal consistency comparison**: the DES equals Eq. (3) plus I·N_it·t_load plus noise (audit D2) |

## E2: execution strategies in the DES (RQ2)
| Item | Value |
|---|---|
| Research question | How do latency, batching, queueing, parallel workers and sessions affect modelled end-to-end time? |
| Hypothesis | Not formally stated |
| Inputs | Per-barrier traces of executed training runs (WBCD, n = 4, L = 2, S = 512, p₂ = 0.001, r = 0.01, seed 0; QKM with N = 120) → `exp2_traces.json`; `device.json` |
| Algorithms | DES strategies: individual (b = 1), batched, session, parallel (async, W workers), parallel + session |
| Grid | latency {0.01, 0.05, 0.1, 0.5, 1} s; queue {0, 0.1, 0.5, 1} s; b {1, 4, 8, 16, 32, 64}; W {1, 2, 4, 8}. Key comparison: b = 16, 100 ms latency, 500 ms queue, W = 4. |
| Seeds | 10 per grid cell; 20 paired seeds for the key comparison (DES seed = seed·7919 + 17, shared by strategies) |
| Statistics | Paired Wilcoxon (primary) and paired t on log times; Holm over the 24 key contrasts |
| Raw | `exp2_des.csv`, `exp2_traces.json` (`exp2_systems.py`); `exp2_des_parallel_session_v2.csv` (`exp2_parallel_session.py`) |
| Processed | batching, worker, overhead-share and session tables (`analyse_exp2.py`); paired key comparison (`analyse_exp2_v2.py`) |
| Manuscript | Sec. 7.2; Table 9; Figs. 6, 7 and 8 |
| Compute | `exp2_systems`: 86 s; `exp2_parallel_session`: 2 s (measured; both reproduced byte-identically) |
| Supplied status | raw (v1 and v2 runs); processed |

### E2-S: sensitivity to assumed parameters (part of RQ2)
| Item | Value |
|---|---|
| Grid | t_load {0, 0.1, 0.5, 2} ms × latency {0.01, 0.1, 1} s × queue {0, 0.5} s × 5 strategies × 3 workloads; b = 16, W = 4; 20 paired seeds (72 cells). Worker sweep W ∈ {1, 2, 4, 8}, 10 seeds. |
| Statistics | 252 paired Wilcoxon contrasts (4 per cell; the session contrast only where queueing > 0), Holm over 252 |
| Raw / processed | `exp2_sensitivity_v3.csv` (`exp2_sensitivity_v3.py`) / `sensitivity_*_v3` (`analyse_sensitivity_v3.py`) |
| Manuscript | Sec. 7.2; Table 10 (`make_table_sens_v3.py`) |
| Compute | 26 s (measured; reproduced byte-identically) |
| Key results | Batching < individual in 72/72 cells; session < batched in 36/36 cells with queue > 0; async+session strictly fastest in 33/72, fastest or tied in 69/72, within 1% in 71/72; SPSA async slower than session in only 8/12 (fails at 1 s latency). **No strategy is universally fastest.** |

## E3: quantum vs classical classification (RQ3)
| Item | Value |
|---|---|
| Research question | How do simulated VQCs and a QKM compare with tuned classical baselines under controlled conditions? |
| Hypothesis | Not formally stated; no quantum advantage is claimed |
| Design | Baseline n = 4, L = 2, S = 512, p₂ = 0.001, r = 0.01. One factor at a time: L ∈ {1, 2, 3}; S ∈ {128, 256, 512, 1024}; p₂ ∈ {0, 0.001, 0.005, 0.01}; r ∈ {0, 0.01, 0.03, 0.05}; n ∈ {4, 6, 8} (readout noise only). |
| Hyperparameters | From `configs/optimisers.json` (pilot on WBCD, seeds 900–902):<br>PS: Adam lr 0.1, I = 50, B = 16<br>SPSA: a = 1.5, c = 0.1, I = 100, B = 16<br>COBYLA: rhobeg 0.3, 100 evaluations, fixed batch of 32<br>QKM: N_train ≤ 120 (stratified), C ∈ {0.1, 1, 10, 100} chosen on validation<br>Classical: LR, RBF-SVM, RF, GB, 4 candidates each, chosen on validation |
| Symmetric tuning (v3) | 4 candidates per optimiser, selected per seed on validation (`exp3_symtune_v3.py`; 720 runs) |
| Seeds | 20 at the baseline (seeds 0–19), 10 otherwise (0–9); the same split per seed for every model |
| Statistics | Paired Wilcoxon (primary) + paired t, d_z, rank-biserial r.<br>**Holm families: primary = the 12 comparisons with the validation-selected classical model (RBF-SVM); secondary = the other 36; symmetric tuning = 9; factor sweeps = 162.**<br>BCa bootstrap intervals (100,000 resamples); percentile and t intervals retained. |
| Raw | `exp3_quantum.jsonl` + `exp3_classical.jsonl` (`exp3_ml.py`, v1)<br>`exp3_qkm_v2.jsonl` (`exp3_qkm_rerun.py`)<br>`exp3_quantum_v2.jsonl` (derived, `build_exp3_v2.py`)<br>`exp3_qkm_timing_v3.jsonl`, `exp3_symtune_v3.jsonl` (v3)<br>`exp3_quantum_v3.jsonl` (derived by `analyse_v3.py`: v2 rows with the corrected QKM host time) |
| Processed | `exp3_*summary.csv`, `exp3_base_quantum_vs_classical_tests.csv` (columns `w_p_holm_primary`, `w_p_holm`), `exp3_factor_effects.csv`, `exp3_symtune_*_v3.csv`, `resource_accounting_v3.csv`, `seed_sensitivity_*_v3.csv`, `exp3_width_qkm_vs_classical_v2.csv` |
| Manuscript | Sec. 7.3; Tables 11 and 12; Figs. 9, 10 and 11 |
| Compute | Full `exp3_ml.py` is the dominant cost (many hours on 2 cores; not re-executed for this release). Smoke mode (5 tasks): 9 s, and reproduced the corresponding supplied production rows exactly. For QKM timing, symmetric tuning and the QKM rerun, see `FINAL_GITHUB_READINESS_REPORT.md` §C. |
| Supplied status | raw (v1, v2, v3), derived, processed |

## E4: matched-budget evaluation (RQ4)
| Item | Value |
|---|---|
| Research question | Does comparison at matched resource budgets change conclusions? |
| Inputs | E3 checkpoint records (seeds 0–9; conditions base, L1, L3, S128, S256, S1024) |
| Algorithm | A configuration = (model, condition, checkpoint). Cost = mean training shots (alternatives: simulated QPU time, modelled end-to-end time). For each budget C₀, select the configuration with the highest mean **validation** accuracy among those with cost ≤ C₀; report mean **test** accuracy. **Only configurations present for all 10 seeds** (v4; 3 COBYLA L1 it75 configurations excluded). |
| Statistics | Paired Wilcoxon between optimisers at matched shots, Holm over 30; BCa intervals |
| Outputs | `exp4_quantum_with_costs_v3.csv`, `exp4_matched_budget_curves.csv`, `exp4_optimiser_tests_matched_shots.csv`, `exp4_excluded_incomplete_configs_v4.csv` (`exp4_exp5.py`) |
| Manuscript | Sec. 7.4; Tables 12 and 13; Fig. 12 |
| Compute | about 40 s together with E5 (measured) |
| Supplied status | processed (derived from raw E3) |

## E5: resource-normalised metrics (RQ4)
| Item | Value |
|---|---|
| Research question | Are R_QC and Ψ_R informative and stable? |
| Algorithm | R_QC = (A_Q/A_C)/(C_Q/C_C) for 480 combinations (3 datasets × 4 quantum × 4 classical × 5 quantum cost definitions × 2 classical cost definitions). Ψ_R along the shots, depth and training-length paths (93 pairs). |
| Uncertainty | σ from independent errors (Eqs. 7 and 8) and a covariance-aware delta method; paired bootstrap with one seed-index vector. "Resolved" = conditions (a)–(c) **and** CI excludes 0 **and** abs(Ψ) > 2σ_cov. |
| Seeds | 10 |
| Outputs | `exp5_rqc.csv`, `exp5_rqc_ranking.csv`, `exp5_rqc_incremental_value.json`, `exp5_psi.csv` |
| Manuscript | Sec. 7.5; Tables 14 and 15; Figs. 13 and 14 |
| Supplied status | processed |
