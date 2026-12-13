# results/: classification of every output file

**Classes:**
- **raw**: written by an experiment script; never edited afterwards.
- **derived raw**: built deterministically from other raw files.
- **processed**: summaries and statistical tests written by `analysis/` scripts.
- **figure/table**: rendered outputs.
- **historical**: outputs of earlier project versions. They are kept to explain corrections and are not used for current claims.

**No file here is synthetic, illustrative or hand-edited.** Integrity manifests:
- `SHA256SUMS_raw_v3.txt` covers the four raw files added in v3.
- `SHA256SUMS_release.txt` covers all 17 raw and 43 processed files at release preparation.
- `historical/raw_v1_original/SHA256SUMS.txt` and `historical/raw_v2_frozen/SHA256SUMS.txt` cover the earlier versions.

Check them with `python reproducibility/verify_checksums.py`.

**Version of a raw file.** This is the project version whose run produced it. "v1 run" means the file is byte-identical to `historical/raw_v1_original/` (and to `raw_v2_frozen/`). These files were produced once, in v1, and never regenerated.

**Host-measured columns.** Columns whose names contain `host` or end in `seconds_measured` are wall-clock times on the run machine. They are not reproducible across machines; see `reproducibility/environment.md`.

## results/raw/ (17 files, about 34 MB)
| File | Class | Version | Producer | Content |
|---|---|---|---|---|
| `pilot_hparams.csv` | raw | v1 run | `experiments/pilot.py` | Hyper-parameter pilot on WBCD validation data, seeds 900–902 (source of `configs/optimisers.json`) |
| `exp1_counts.csv` | raw | v1 run | `experiments/exp1_validation.py` | E1: counted vs analytical circuits and shots per grid point |
| `exp1_times.csv` | raw | v1 run | `exp1_validation.py` | E1: DES time vs Eq. (3) per grid point and DES seed (52,480 rows) |
| `exp1_eq9.csv` | raw | v1 run | `exp1_validation.py` | E1: async model vs DES, b = 1 subset |
| `exp1_ablation.csv` | raw | v1 run | `experiments/exp1_ablation.py` | E1: DES with components switched off (t_load, jitter, classical time) |
| `exp2_traces.json` | raw | v1 run | `experiments/exp2_systems.py` | Per-barrier circuit traces of executed training runs (DES workloads) |
| `exp2_des.csv` | raw | v1 run | `exp2_systems.py` | E2: DES grid and the 20-seed key comparison |
| `exp2_des_parallel_session_v2.csv` | raw | v2 run | `experiments/exp2_parallel_session.py` | E2: the "parallel + session" strategy added in v2 |
| `exp2_sensitivity_v3.csv` | raw | v3 run | `experiments/exp2_sensitivity_v3.py` | E2-S: 72-cell sensitivity grid and worker sweep |
| `exp3_quantum.jsonl` | raw | v1 run | `experiments/exp3_ml.py` | E3: VQC and the **v1** QKM runs. The v1 QKM rows are superseded by `exp3_qkm_v2.jsonl`; the v1 kernel used a non-stratified training subsample. |
| `exp3_classical.jsonl` | raw | v1 run | `exp3_ml.py` | E3: classical baselines, all candidates |
| `exp3_errors.jsonl` | raw | v1 run | `exp3_ml.py` | Failed tasks. **Empty: no task failed.** |
| `exp3_qkm_v2.jsonl` | raw | v2 run | `experiments/exp3_qkm_rerun.py` | E3: QKM re-run with a stratified subsample and inference counts |
| `exp3_quantum_v2.jsonl` | derived raw | v2 | `experiments/build_exp3_v2.py` | VQC rows of `exp3_quantum.jsonl` + QKM rows of `exp3_qkm_v2.jsonl`, with provenance column |
| `exp3_qkm_timing_v3.jsonl` | raw | v3 run | `experiments/exp3_qkm_timing_v3.py` | QKM host-time split into training, validation and test Gram |
| `exp3_quantum_v3.jsonl` | derived raw | v3 | `analysis/analyse_v3.py` | `exp3_quantum_v2.jsonl` with the QKM host-time columns corrected from the v3 timing run. Accuracies and counts are unchanged. |
| `exp3_symtune_v3.jsonl` | raw | v3 run | `experiments/exp3_symtune_v3.py` | E3: symmetric tuning, 4 candidates per optimiser |

Not in `raw/`:
- `historical/*/exp4_quantum_with_costs.csv` is the v1/v2 version of a processed E4 file. It was superseded by `processed/exp4_quantum_with_costs_v3.csv`.
- Smoke-test outputs (`raw/smoke/`) are regenerated on demand and ignored by git.

## results/processed/ (43 files)
**Column meanings:**
- **Producer**: the script that writes the file.
- **Read by**: the manuscript-generation scripts that read it. `make_figures_v3`, `make_tables_v3` and `make_table_sens_v3` produce figures and tables, `numbers_registry_v4` produces the manuscript macros, and `verify_v3` runs consistency checks.
- **Supporting**: the file is not read by manuscript generation but documents intermediate results.

| File | Producer | Read by | Class |
|---|---|---|---|
| `exp1_ablation_summary.csv` | experiments/exp1_ablation.py | make_tables_v3.py, numbers_registry_v4.py, make_figures_v3.py | processed; feeds manuscript |
| `exp1_cobyla_nfev.csv` | analyse_exp1.py | — | processed; supporting (not read by manuscript generation) |
| `exp1_count_summary.csv` | analyse_exp1.py | — | processed; supporting (not read by manuscript generation) |
| `exp1_eq9_error.csv` | analyse_exp1.py | make_tables_v3.py, numbers_registry_v4.py | processed; feeds manuscript |
| `exp1_time_error_by_workflow_tsub.csv` | analyse_exp1.py | — | processed; supporting (not read by manuscript generation) |
| `exp1_time_error_overall.csv` | analyse_exp1.py | — | processed; supporting (not read by manuscript generation) |
| `exp2_batching_speedup_q0.csv` | analyse_exp2.py | numbers_registry_v4.py, make_figures_v3.py | processed; feeds manuscript |
| `exp2_batching_time_q0.csv` | analyse_exp2.py | — | processed; supporting (not read by manuscript generation) |
| `exp2_key_comparison_summary.csv` | analyse_exp2_v2.py, analyse_exp2.py | make_tables_v3.py, numbers_registry_v4.py, make_figures_v3.py | processed; feeds manuscript |
| `exp2_key_comparison_summary_v2.csv` | analyse_exp2_v2.py | make_tables_v3.py, numbers_registry_v4.py, make_figures_v3.py | processed; feeds manuscript |
| `exp2_key_comparison_tests.csv` | analyse_exp2_v2.py, analyse_exp2.py | verify_v3.py, numbers_registry_v4.py | processed; feeds manuscript |
| `exp2_key_comparison_tests_paired_v2.csv` | analyse_exp2_v2.py | verify_v3.py, numbers_registry_v4.py | processed; feeds manuscript |
| `exp2_overhead_share.csv` | analyse_exp2.py | numbers_registry_v4.py | processed; feeds manuscript |
| `exp2_session_effect_b16.csv` | analyse_exp2.py | numbers_registry_v4.py | processed; feeds manuscript |
| `exp2_worker_speedup_q0.csv` | analyse_exp2.py | numbers_registry_v4.py, make_figures_v3.py | processed; feeds manuscript |
| `exp3_base_quantum_vs_classical_tests.csv` | analyse_exp3.py | make_tables_v3.py, numbers_registry_v4.py | processed; feeds manuscript |
| `exp3_classical_summary.csv` | analyse_exp3.py | make_tables_v3.py, verify_v3.py, numbers_registry_v4.py, make_figures_v3.py | processed; feeds manuscript |
| `exp3_factor_effects.csv` | analyse_exp3.py | numbers_registry_v4.py | processed; feeds manuscript |
| `exp3_quantum_summary.csv` | analyse_exp3.py | make_tables_v3.py, verify_v3.py, numbers_registry_v4.py, make_figures_v3.py | processed; feeds manuscript |
| `exp3_symtune_selected_v3.csv` | analyse_v3.py | numbers_registry_v4.py | processed; feeds manuscript |
| `exp3_symtune_summary_v3.csv` | analyse_v3.py | make_tables_v3.py, numbers_registry_v4.py | processed; feeds manuscript |
| `exp3_symtune_tests_v3.csv` | analyse_v3.py | make_tables_v3.py, numbers_registry_v4.py | processed; feeds manuscript |
| `exp3_width_qkm_vs_classical_v2.csv` | analyse_exp3_width_v2.py | numbers_registry_v4.py | processed; feeds manuscript |
| `exp4_excluded_incomplete_configs_v4.csv` | exp4_exp5.py | numbers_registry_v4.py | processed; feeds manuscript |
| `exp4_matched_budget_curves.csv` | exp4_exp5.py | make_tables_v3.py, verify_v3.py, numbers_registry_v4.py, make_figures_v3.py | processed; feeds manuscript |
| `exp4_optimiser_tests_matched_shots.csv` | exp4_exp5.py | numbers_registry_v4.py | processed; feeds manuscript |
| `exp4_quantum_with_costs_v3.csv` | exp4_exp5.py | verify_v3.py, numbers_registry_v4.py, make_figures_v3.py | processed; feeds manuscript |
| `exp5_psi.csv` | exp4_exp5.py | make_tables_v3.py, numbers_registry_v4.py, make_figures_v3.py | processed; feeds manuscript |
| `exp5_rqc.csv` | exp4_exp5.py | make_tables_v3.py, verify_v3.py, numbers_registry_v4.py, make_figures_v3.py | processed; feeds manuscript |
| `exp5_rqc_incremental_value.json` | exp4_exp5.py | numbers_registry_v4.py | processed; feeds manuscript |
| `exp5_rqc_ranking.csv` | exp4_exp5.py | numbers_registry_v4.py | processed; feeds manuscript |
| `model_ext_A_blocking.csv` | model_extensions_v2.py | — | processed; supporting (not read by manuscript generation) |
| `model_ext_A_full_grid.csv` | model_extensions_v2.py | make_tables_v3.py, numbers_registry_v4.py | processed; feeds manuscript |
| `model_ext_B_async.csv` | model_extensions_v2.py | numbers_registry_v4.py | processed; feeds manuscript |
| `model_ext_B_async_cells.csv` | model_extensions_v2.py | — | processed; supporting (not read by manuscript generation) |
| `resource_accounting_v3.csv` | analyse_v3.py | make_tables_v3.py, numbers_registry_v4.py | processed; feeds manuscript |
| `seed_sensitivity_e2_v3.csv` | analyse_v3.py | numbers_registry_v4.py | processed; feeds manuscript |
| `seed_sensitivity_e3_v3.csv` | analyse_v3.py | numbers_registry_v4.py | processed; feeds manuscript |
| `sensitivity_eq3_vs_tload_v3.csv` | analyse_sensitivity_v3.py | — | processed; supporting (not read by manuscript generation) |
| `sensitivity_strategy_v3.csv` | analyse_sensitivity_v3.py | — | processed; supporting (not read by manuscript generation) |
| `sensitivity_summary_v3.json` | analyse_sensitivity_v3.py | make_table_sens_v3.py, numbers_registry_v4.py | processed; feeds manuscript |
| `sensitivity_tests_v3.csv` | analyse_sensitivity_v3.py | — | processed; supporting (not read by manuscript generation) |
| `sensitivity_workers_v3.csv` | analyse_sensitivity_v3.py | — | processed; supporting (not read by manuscript generation) |
The `*_v2`, `*_v3` and `*_v4` suffixes mark the project version that introduced a file. All 43 files are current: the full analysis pipeline regenerated each of them byte-identically from `raw/` during release preparation.

## results/figures/ and results/tables/
- `figures/fig03`–`fig14` (`.png`, `.pdf`, `.source.txt`): produced by `analysis/make_figures_v3.py`. Each `.source.txt` lists the data files and script behind the figure, with repository-relative paths. The PDFs are mirrored to `manuscript/figures/`.
- `tables/tab_*.csv` and `tab_*.tex`: produced by `analysis/make_tables_v3.py` and `make_table_sens_v3.py`. The `.tex` versions are mirrored to `manuscript/tables/`.

## results/historical/ (about 48 MB)
| Directory | Content | Why kept |
|---|---|---|
| `raw_v1_original/` | Raw outputs as first produced (v1) + `SHA256SUMS.txt` | Proves that the current v1-run raw files are the original runs |
| `raw_v2_frozen/` | Raw state frozen at v2 + `SHA256SUMS.txt` | Shows what v2 added |
| `processed_v1_original/` | v1 processed outputs | Explains corrections: the v1 QKM subsample, Holm family, percentile CIs, E4 candidate rule |
| `processed_v2_frozen/` | v2 processed outputs | As above, for v2 → v3/v4 |
| `figures_v2_frozen/` | v2 figures. Their `.source.txt` files contain the absolute paths of the machine that made them; they are kept unchanged as historical records. | Compare with the current figures |
| `reports/` | v1/v2 methodology, stage and statistics reports; `audit_report*.json`; the v1 results-section draft | Provenance of earlier claims |

**Do not cite numbers from `historical/`.** The current values are in `processed/` and `manuscript/results_macros.tex`.
