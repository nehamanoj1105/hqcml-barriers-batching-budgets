# Project inventory (Stage A: inspection of the source project)

**Source project inspected:** `final_fgcs_revision/` (manuscript and analysis version v4, 11 December 2026). It contains:
- `experiment_code/` with code, configs, results, figures and tests;
- `manuscript_build/` with the LaTeX sources;
- `audit/` with the independent audit;
- top-level reports.

This is the version from which the current manuscript PDF is built. The source project was hashed before any work began (425 files, SHA-256) and verified unchanged afterwards; see `FINAL_GITHUB_READINESS_REPORT.md` §E.

Each script was inspected by reading its implementation (docstring, imports, files read and written, write mode), not inferred from its name.

> **Note on the task brief.** The brief describes the v3 state: production scripts `*_v3`, percentile bootstrap, a Holm family of 48, and 342 traceability rows. Since then the source project has moved to v4:
> - `numbers_registry_v4.py` replaced `numbers_registry_v3.py`;
> - BCa intervals and the 12-test primary Holm family are implemented;
> - the complete-seed rule in E4 is implemented;
> - the traceability matrix has 359 rows, 204 independently verified.
>
> This inventory and the release describe the **actual current state**, and every place where it differs from the brief is flagged.

## 1. Directory structure (source)
```
final_fgcs_revision/
├── experiment_code/
│   ├── src/hqcml/            12 modules (incl. plotting.py)
│   ├── experiments/          32 scripts (experiments, analyses, generators, legacy)
│   ├── configs/              device.json, optimisers.json
│   ├── tests/                test_core.py (23 functions, 44 parametrised tests), test_audit_v4.py (10 functions, 11 tests)
│   ├── results/raw/          18 files + smoke/ (36 MB)
│   ├── results/raw_v1_original/ (20 MB), raw_v2_frozen/ (27 MB)   frozen historical raw outputs, SHA-256 listed
│   ├── results/processed/    43 files (v4); processed_v1_original/, processed_v2_frozen/
│   ├── figures/              fig03–fig14 (.png, .pdf, .source.txt)
│   ├── reports/              methodology/stage reports, logs, verify_v3.json, analyse_v3_checks.json
│   ├── run_all_v3.sh, run_all_v4.sh, environment.txt, README_v2.md, README_v3.md
├── manuscript_build/         p0–p6 .tex, assemble.py, results_macros.tex, revised_references.bib, tables/, figures/, stub elsarticle class
├── audit/                    Phase-1 reports, scripts a01–a06, outputs
└── *.md, *.csv, *.xlsx       v4 reports, traceability matrix, modification sheet
```

## 2. Source modules (`src/hqcml/`)
| Module | Purpose (from the implementation) |
|---|---|
| `simulator.py` | Batched state-vector and density-matrix simulator. RY/RZ/RX matrices; CNOT as a basis permutation; two-qubit depolarising channel ρ ↦ (1−p)ρ + p/15 Σ_{P≠II} PρP. |
| `circuits.py` | Angle encoding + L layers of RY·RZ + CNOT ring. Z-expectation with readout scaling (1−2r); compute–uncompute kernel overlap; binomial shot sampling; gate counts. |
| `vqc.py` | `Executor` (counts circuits and shots, records the per-barrier trace) and `VQC` with parameter shift + Adam, SPSA and SciPy COBYLA. Checkpoint recording. |
| `kernel.py` | Fidelity quantum kernel: training Gram matrix N(N−1)/2, validation/test inference N·N_eval; SVC with precomputed kernel; circuit counting. |
| `baselines.py` | Logistic regression, RBF-SVM, random forest and gradient boosting, each with 4 candidates selected on validation. |
| `des.py` | Heap-based discrete-event simulator: blocking or async submission, batching, lognormal latency, exponential queueing, sessions, W workers, t_load, Gaussian classical time. `t_shot_from_gates`. |
| `workload.py` | Converts executor traces or analytical counts into DES traces. |
| `analytic.py` | Analytical counts and time models (docstrings use the old equation numbering 5, 8, 9, 11). |
| `metrics.py` | Matched-budget curve, R_QC, Ψ_R and their σ, t-interval, **BCa** and percentile bootstrap, paired Wilcoxon/t with d_z and r_rb, Holm, paired bootstrap. |
| `data.py` | WBCD, Wine, Digits 3 vs 8 from scikit-learn. Stratified 60/20/20 split; scaler, PCA and min-max scaling fitted on the training split only. |
| `plotting.py` | Matplotlib style; `save()` writes PNG, PDF and a `.source.txt` list of input files. |

## 3. Experiment scripts (producers of raw outputs)
| Script | Purpose | Inputs | Outputs (results/raw) | Status |
|---|---|---|---|---|
| `pilot.py` | Hyperparameter pilot on validation (WBCD, seeds 900–902) | sklearn data | `pilot_hparams.csv` | production (provenance of `optimisers.json`) |
| `exp1_validation.py` | E1: analytical vs instrumented counts; Eq. (3) vs DES time | configs | `exp1_counts.csv`, `exp1_times.csv`, `exp1_eq9.csv` (overwrites) | production (v1 run; output unchanged since) |
| `exp1_ablation.py` | E1 ablation of DES effects | `device.json` | `exp1_ablation.csv` (+ processed summary) | production |
| `exp2_systems.py` | E2: batching, latency, workers, queueing, sessions; records the executed traces | configs | `exp2_des.csv`, `exp2_traces.json` | production |
| `exp2_parallel_session.py` | E2: adds the async+session strategy | imports `exp2_systems` | `exp2_des_parallel_session_v2.csv` | production (v2) |
| `exp2_sensitivity_v3.py` | DES sensitivity grid: t_load × latency × queue; worker sweep | imports `exp2_systems` | `exp2_sensitivity_v3.csv` (8,640 rows) | production (v3) |
| `exp3_ml.py` | E3: VQC and QKM conditions plus classical baselines; has a `smoke` mode | configs, sklearn data | `exp3_quantum.jsonl`, `exp3_classical.jsonl`, `exp3_errors.jsonl`. **Appends and skips completed tasks.** | production (VQC rows and classical rows) |
| `exp3_qkm_rerun.py` | v2: reruns all QKM tasks with stratified subsampling | imports `exp3_ml` | `exp3_qkm_v2.jsonl` | production (v2) |
| `build_exp3_v2.py` | Assembles `exp3_quantum_v2.jsonl` from v1 VQC rows and v2 QKM rows | raw | `exp3_quantum_v2.jsonl` (derived) | production (v2) |
| `exp3_qkm_timing_v3.py` | v3: QKM reruns with split train/val/test timing and counts | imports `exp3_ml` | `exp3_qkm_timing_v3.jsonl` | production (v3) |
| `exp3_symtune_v3.py` | v3: symmetric tuning (4 candidates per optimiser) | imports `exp3_ml` | `exp3_symtune_v3.jsonl` | production (v3) |

## 4. Analysis, generator and verification scripts
| Script | Purpose | Reads | Writes | Status |
|---|---|---|---|---|
| `analyse_exp1.py` | E1 processed tables | raw exp1_* | processed exp1_* | production |
| `analyse_exp2.py` | E2 batching, workers, overhead share, session effect | `exp2_des.csv` | processed exp2_* (incl. the v1 key comparison) | production (key-comparison output superseded by v2) |
| `analyse_exp2_v2.py` | E2 key comparison as paired data | `exp2_des.csv`, parallel-session file | `exp2_key_comparison_*_v2.csv` | production |
| `model_extensions_v2.py` | Eq. (4)/(5) checks against the DES | raw exp1/exp2 | `model_ext_*.csv` | production |
| `analyse_exp3.py` | E3 summaries (BCa, percentile, t), primary/secondary tests, factor effects | `exp3_quantum_v3.jsonl`, `exp3_classical.jsonl` | `exp3_*summary.csv`, tests, factor effects | production (v4) |
| `analyse_exp3_width_v2.py` | QKM at n = 6, 8 vs classical | `exp3_quantum_v2.jsonl` | `exp3_width_qkm_vs_classical_v2.csv` | production (feeds `\NWqkm*`) |
| `analyse_sensitivity_v3.py` | Sensitivity conclusions C1–C5, tests | sensitivity raw | `sensitivity_*_v3` | production |
| `analyse_v3.py` | Symmetric tuning, QKM reproduction check, accounting, seed subsampling. **Rebuilds derived `results/raw/exp3_quantum_v3.jsonl`** (byte-identical on rerun). | raw v2/v3 | processed v3 files, `reports/analyse_v3_checks.json` | production |
| `exp4_exp5.py` | E4 matched budget (complete-seed rule, v4); E5 R_QC and Ψ_R | `exp3_quantum_v3.jsonl` | `exp4_*`, `exp5_*` | production (v4) |
| `make_figures_v3.py` | Figs. 3–14 | processed and raw | `figures/` | production |
| `make_tables_v3.py` | Tables 7, 8, 9, 11, 12, 13, 14, 15 (+5) | processed | `manuscript_build/tables/` | production (v4 asterisks) |
| `make_table_sens_v3.py` | Table 10 | sensitivity summary | `tables/tab_sens.*` | production |
| `numbers_registry_v4.py` | All 350 manuscript macros + traceability CSV | processed, raw, audit CSVs | `results_macros.tex`, `results_traceability.csv` | **production (supersedes `_v3`)** |
| `verify_v3.py` | Pipeline self-check from raw files | raw/processed | `reports/verify_v3.json` | production (verification) |
| `make_figures.py`, `make_figures_v2.py`, `make_tables.py`, `numbers_registry.py`, `numbers_registry_v3.py` | Superseded generators | – | would overwrite v4 outputs with v1/v2/v3 numbering | **legacy** |
| `stats_report.py` | Writes `reports/07_statistics_report.md` from v1 processed tables | v1 key comparison | report | **legacy** |
| `audit.py` | v2 sample re-execution audit | raw v2 | `audit_report_v2.json` | **legacy** (historical verification) |

## 5. Experiment dependencies (production order)
```
pilot ─► optimisers.json (manual; recorded in the file's _source)
exp1_validation, exp1_ablation ─► analyse_exp1, model_extensions_v2
exp2_systems ─► exp2_parallel_session ─► analyse_exp2, analyse_exp2_v2
exp2_systems (traces, module) ─► exp2_sensitivity_v3 ─► analyse_sensitivity_v3 ─► make_table_sens_v3
exp3_ml ─► exp3_qkm_rerun ─► build_exp3_v2 ─► exp3_qkm_timing_v3, exp3_symtune_v3 ─► analyse_v3 (builds exp3_quantum_v3)
          ─► analyse_exp3, analyse_exp3_width_v2 ─► exp4_exp5 ─► make_figures_v3, make_tables_v3
all processed ─► numbers_registry_v4 (also reads audit/a03–a05) ─► manuscript macros
```

## 6. Tests and reproducibility mechanisms
- **Tests:** `tests/test_core.py` (44 parametrised tests) and `tests/test_audit_v4.py` (11 tests: optimiser counting, leakage, selection, BCa, covariance, t_load, session with W > 1, noisy kernel). All 55 pass in the source environment.
- **Reproducibility mechanisms:**
  - frozen raw directories with SHA-256 lists, and `SHA256SUMS_raw_v3.txt`;
  - a `.source.txt` file per figure;
  - every manuscript number is a macro with a source;
  - `run_all_v4.sh` (analysis-only by default; rebuilt the macros byte for byte);
  - `verify_v3.py`;
  - independent audit scripts a01–a06.

## 7. Missing or ambiguous information (carried into the release documentation)
1. **Absolute paths.**
   - The audit scripts a01–a06 hard-code `/home/claude/work/...`. *(Fixed in the release: the scripts now resolve the repository root from their own location.)*
   - Figure `.source.txt` files record absolute paths.
   - `numbers_registry_v4.py`, `make_tables_v3.py` and `make_table_sens_v3.py` write outside `experiment_code/` (to `../manuscript_build`).
2. **Rerun hazards.** `exp3_ml.py` appends and skips completed tasks, and the experiment scripts overwrite `results/raw/`. Re-executing experiments in place would mix or overwrite the supplied outputs.
3. **Incomplete pipeline coverage.** `run_all_v4.sh` does not rerun `analyse_exp1`, `analyse_exp2`, `analyse_exp2_v2`, `model_extensions_v2` or `analyse_exp3_width_v2`; their processed outputs are static inputs.
4. **Pilot step not automated.** `optimisers.json` was set manually from `pilot_hparams.csv`. Its `_source` field records this; no script writes it.
5. **Historical raw files in `results/raw/`.**
   - `exp3_quantum.jsonl` (v1 run, including the v1 non-stratified QKM rows, superseded by `exp3_quantum_v2.jsonl`);
   - `exp4_quantum_with_costs.csv` (v2 derived file);
   - `exp3_errors.jsonl` (empty);
   - `smoke/`.
6. **Stale numbering and versions.** `analytic.py` docstrings and some test names use old equation numbers. `numbers_registry_v4.py` still has a "v3" docstring.
7. **No licence, citation file, packaging metadata (`pyproject.toml`) or `.gitignore`.**
8. **The datasets** are loaded from the copies bundled with scikit-learn (`load_breast_cancer`, `load_wine`, `load_digits`); no download is needed. Their original sources are the UCI repository datasets cited in the manuscript.
