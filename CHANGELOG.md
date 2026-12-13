# Changelog

**Dates.** Exact dates of the v1–v3 milestones were not recorded and are not given here. The only dates stated are those that appear in project artefacts:
- the v3 snapshot archive is named `v3_snapshot_20261211_1146`;
- this release was prepared on 2026-12-11.

The version numbers v1–v4 are the project's internal revision labels. They are not software releases. `pyproject.toml` declares `0.4.0` to match v4. **No version has been published.**

## Unreleased: submission package (2026-12-13)
- Added `submission/`: the rewritten manuscript *Barriers, batching and budgets* (30 pages), supplementary material (9 pages) and highlights. Its numbers were checked against the generated macros, tables and raw data; no result values changed.
- Repository URL set to https://github.com/nehamanoj1105/hqcml-barriers-batching-budgets in `CITATION.cff`, `README.md` and the Data availability section of `submission/1_Manuscript/source/main.tex`; `CITATION.cff` also carries the new manuscript title.

## [0.4.0] / v4: FGCS final revision, prepared for release (2026-12-11; unpublished)
### Release preparation (no change to methods, seeds or results)
- Reorganised the project into a repository layout (`REPOSITORY_STRUCTURE.md`; full path map in `REPOSITORY_PATH_MAP.csv`).
- Made scripts portable. Only path changes were made, listed in `FINAL_GITHUB_READINESS_REPORT.md` §B:
  - repository-relative paths in the analysis scripts, the audit scripts and `plotting.save`;
  - `HQCML_AUDIT_OUT` override for audit outputs.
- Added:
  - `reproducibility/run_all.sh`, which runs in a workspace copy with logging, a stop on the first failure and a comparison with the supplied outputs;
  - `verify_checksums.py`, `verify_results.py` and `compare_outputs.py`;
  - `pyproject.toml`, `tests/test_release.py` and the documentation.
- Regenerated the figures from unchanged data. The PNGs are pixel-identical and the `.source.txt` files now hold repository-relative paths.
- Regenerated the processed outputs, tables and `results_macros.tex`; all are byte-identical to the supplied v4 files.
### v4 revision (scientific; from the Phase-1 audit; recomputation from existing raw data only, no new experiments)
- E3 Holm correction: **primary family of 12** comparisons against the validation-selected classical model, with a secondary family of 36. The 48-test values are retained (`w_p_holm`).
- Accuracy intervals: **BCa bootstrap** with 100,000 resamples. Percentile and t-intervals are retained as sensitivity columns.
- E4: candidates must be present for all 10 seeds. This excluded 3 COBYLA L1 configurations and changed no Table 13 selection.
- Manuscript wording corrected for audit findings D1–D3 and D5–D11 (see `audit/reports/KNOWN_AUDIT_FINDINGS.md`).
- 11 tests added (`tests/test_audit_v4.py`). Independent audit scripts a04 and a05 added.
- `numbers_registry_v4.py` replaced `numbers_registry_v3.py`.

## v3: second revision
- New experiments (new raw files, checksums in `results/SHA256SUMS_raw_v3.txt`):
  - symmetric VQC tuning (`exp3_symtune_v3.jsonl`, 720 runs);
  - QKM timing split (`exp3_qkm_timing_v3.jsonl`, 420 runs);
  - DES sensitivity grid (`exp2_sensitivity_v3.csv`).
- Derived `exp3_quantum_v3.jsonl`, in which the QKM host time is replaced by the training-Gram time. The v2 value is kept in a separate column.
- Resource accounting and seed-sensitivity analyses added.

## v2: first revision
- QKM re-run with a stratified training subsample and inference-circuit counts (`exp3_qkm_v2.jsonl`). The v1 QKM rows remain in `exp3_quantum.jsonl` but are superseded.
- "Parallel + session" strategy added to E2 (`exp2_des_parallel_session_v2.csv`). Paired E2 tests were introduced.
- Extended time models (Eqs. 4 and 5) compared with the DES (`model_extensions_v2.py`).
- The v2 raw, processed and figure state is frozen in `results/historical/*_v2_frozen/`.

## v1: original study
- Experiments E1–E3 and the pilot. E4 and E5 were derived from E3.
- Original outputs are in `results/historical/raw_v1_original/` and `processed_v1_original/`. The v1 raw files that remain in use are byte-identical to these.
