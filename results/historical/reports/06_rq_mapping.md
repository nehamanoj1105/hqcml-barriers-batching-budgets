# Mapping: research questions → experiments → equations → results → files

| RQ | Experiment | Manuscript element | Key result (from audit) | Evidence type | Raw → processed | Figure |
|---|---|---|---|---|---|---|
| RQ1: Do Eqs. 8, 9 and 11 predict counts and time? | E1a | Eq. 8, Table 4 | Exact for PS, SPSA and QKM (1,296 + 16 runs). COBYLA a priori: 351/432 exact, MAPE 10.2%, max 80%. A posteriori: exact. | Counted vs analytical | `raw/exp1_counts.csv` → `processed/exp1_count_summary.csv`, `exp1_cobyla_nfev.csv` | – |
| RQ1 | E1b | Eqs. 9, 11 | Eq. 11 MAPE 25.7 / 14.4 / 9.5 / 3.9% at t_sub = 10 / 50 / 100 / 500 ms; underestimates in all cells; ~98% of the gap from per-circuit load time. Eq. 9 (b = 1) MAPE 4.2–4.5% at 10 ms, < 1.3% at ≥ 50 ms. | DES vs analytical | `raw/exp1_times.csv`, `exp1_ablation.csv`, `exp1_eq9.csv` → `processed/exp1_time_*`, `exp1_ablation_summary.csv`, `exp1_eq9_error.csv` | Figs 1, 2 |
| RQ2: How do batching, latency, workers, queueing and sessions change time? | E2 | Eq. 11, §6.1–6.3 | Batching speed-up 4.2–4.6× (10 ms) to 15.5× (1 s) at b = 16, up to 57× at b = 64. Session speed-up 8.0–8.6× at 1 s queue. | DES | `raw/exp2_des.csv` → `processed/exp2_*` | Figs 3, 5 |
| RQ3: Which workflows parallelise? | E2 | §6.2, Table 4 | 8 workers at 10 ms: QKM 7.9×, PS 6.1×, SPSA/COBYLA ≤ 1.65× (barrier-limited). | DES on executed traces | `raw/exp2_des.csv`, `exp2_traces.json` → `processed/exp2_worker_speedup_q0.csv` | Fig 4 |
| RQ4: Accuracy under noise vs tuned baselines | E3 | Eqs. 5–7, 13; §4–5 | No quantum model beat the validation-best classical model. VQCs significantly worse; QKM n.s. vs RBF-SVM. Noise effects n.s.; depth (L = 1) and width (n = 8, SPSA/COBYLA) significant (paired t + Holm). | Simulated circuits; host-measured classical | `raw/exp3_quantum.jsonl`, `exp3_classical.jsonl` → `processed/exp3_*` | Figs 6, 7, 8 |
| RQ5: Matched-budget evaluation | E4 | Eq. 12, §7.3.2 | SPSA is best at ~2×10⁵ shots; QKM above ~10⁶. 0/30 optimiser contrasts significant after Holm. | Counted shots; simulated QPU time; modelled E2E time; host-measured (separate) | `raw/exp4_quantum_with_costs.csv` → `processed/exp4_*` | Fig 9 |
| RQ5: Value of R_QC and Ψ_R | E5 | Eqs. 14–17, §7.4 | R_QC < 1 in all 480 cells, spanning 5.9 decades. var(ln R) 7.79 ≈ var(ln cost ratio) 7.80 vs 0.002 for accuracy. Ψ_R: 84/93 pairs meet conditions (a)–(c), only 33 have CI excluding 0, path-dependent. | Computed from E3/E4 | `processed/exp5_rqc.csv`, `exp5_rqc_ranking.csv`, `exp5_rqc_incremental_value.json`, `exp5_psi.csv` | Fig 10 |

**Contributions tested.**
- (iii) Resource-estimation framework: E1 and E2.
- (iv) Matched-budget evaluation: E4.
- (v) Supplementary indicators: E5.
- (ii) Noise and trainability discussion: E3.
