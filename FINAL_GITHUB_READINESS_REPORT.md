# Final GitHub readiness report

**Repository:** `HQCML_GITHUB_RELEASE/`, prepared from `final_fgcs_revision/` (project state v4).
**Prepared:** 2026-12-11.

**Nothing has been published.**
- No git repository was initialised.
- Nothing was pushed or uploaded.
- No release or DOI was created.

**The source project was not modified.** All 425 of its files (excluding `backup/`) were hashed before the work began and again at the end; the two lists are identical (§E).

**Overall verdict: Ready after author approval.** The repository is technically complete: tests pass, the pipeline reproduces every supplied processed output byte for byte, and the re-executed experiments reproduce their outputs. Publication still needs the author decisions in §H. The most important are the licence, the manuscript source and personal data, and the archive and DOI.

---

## A. Repository organisation
- **Layout:** `README.md`, `REPOSITORY_STRUCTURE.md` (tree and rationale) and `REPOSITORY_PATH_MAP.csv` (421 original files → release path and status).
- **Status counts in the path map:**

  | Status | Files |
  |---|---|
  | Copied unchanged | 293 |
  | Copied unchanged, renamed | 20 |
  | Copied, then modified for portability (paths only) | 16 |
  | Regenerated from unchanged data (figures) | 60 |
  | Regenerated (traceability registry) | 1 |
  | Superseded by a new release file | 3 |
  | Not included | 28 |

- **Not included (28 files):**
  - 22 run logs (21 experiment and analysis logs plus the LaTeX `log.txt`), which contain absolute paths and remain in the source project;
  - 3 smoke-test outputs, which are regenerated on demand;
  - 1 LaTeX `.bbl` build by-product;
  - the `.xlsx` duplicate of the modification sheet;
  - `reports/source_manuscript.tex`, the original pre-revision manuscript (author decision H3).

  `backup/` (the pre-revision snapshot archive) was also left out.
- **Size:**
  - 93.7 MB on disk, 49.5 MB of unique content. The duplicates are byte-identical copies of raw files inside `results/historical/`, and git stores identical content only once.
  - Largest file: 8.0 MB (`results/raw/exp3_quantum_v3.jsonl`). No file exceeds 50 MB, so **Git LFS is not needed**.
- **`.gitignore`** excludes:
  - caches, virtual environments and editor files;
  - LaTeX by-products;
  - `reproduction_workspace/`, `reproducibility/logs/` and `results/raw/smoke/`;
  - `.env`, `*.key` and `*.pem`.

## B. Code changes
Every change, addition, move and rename is listed here and in `REPOSITORY_PATH_MAP.csv`. **No algorithm, hyper-parameter, seed, statistical procedure or experiment definition was changed.**

### Modified (paths and output locations only)
| File | Change | Lines (diff) |
|---|---|---|
| `src/hqcml/plotting.py` | `save()` records data sources relative to the repository root (PNG metadata and `.source.txt`) instead of absolute paths | 7 |
| `analysis/analyse_sensitivity_v3.py`, `model_extensions_v2.py` | add `experiments/` to `sys.path` (they import experiment modules) | 2, 1 |
| `analysis/make_tables_v3.py` | as above; output to `manuscript/tables` | 4 |
| `analysis/make_table_sens_v3.py` | output to `manuscript/tables` | 2 |
| `analysis/make_figures_v3.py` | output to `results/figures` | 2 |
| `analysis/analyse_v3.py` | check JSON to `audit/outputs` | 2 |
| `analysis/verify_v3.py` | reads `analysis/exp4_exp5.py` (moved); JSON to `audit/outputs`, overridable via `HQCML_AUDIT_OUT` | 6 |
| `analysis/numbers_registry_v4.py` | historical inputs read from `results/historical/`; check JSONs from `audit/outputs/`; macros to `manuscript/results_macros.tex`; registry to `audit/traceability/`; source labels updated to match; docstring "v3" → "v4" | 48 |
| `audit/scripts/a01`–`a05` | repository root resolved from the script location; output directory `HQCML_AUDIT_OUT` (default `audit/outputs`) | 10–12 each |
| `audit/scripts/a06_build_traceability_matrix.py` | as above; output uses the release status vocabulary and the column set requested for `result_traceability_matrix.csv` | 53 |
| `environment.txt` | header clarified: v1/v2 package versions were not recorded | 1 |

### Regenerated (same code, same data)
- 12 figures (PNG, PDF and `.source.txt`) and their 12 PDF mirrors in `manuscript/figures/`:
  - PNGs are pixel-identical to the supplied PNGs (maximum difference 0);
  - PDFs render pixel-identically at 100 dpi, with differing `CreationDate`;
  - `.source.txt` files now hold repository-relative paths.
- `audit/traceability/results_traceability.csv`: same values, repository-relative source labels.
- `audit/traceability/result_traceability_matrix.csv`: same 359 rows, release vocabulary.

### Added
| File | Purpose |
|---|---|
| `README.md`, `REPOSITORY_STRUCTURE.md`, `REPOSITORY_PATH_MAP.csv`, `PROJECT_INVENTORY.md`, `SCIENTIFIC_ASSUMPTIONS_AND_LIMITATIONS.md`, `CHANGELOG.md`, `CONTRIBUTING.md`, `FINAL_GITHUB_READINESS_REPORT.md` | Documentation |
| `LICENSE` | **Placeholder; no licence granted** |
| `CITATION.cff` | Unpublished, no DOI or ORCID; name split marked for author review |
| `pyproject.toml`, `requirements.txt`, `environment.yml`, `.gitignore` | Packaging and environment |
| `data/README.md`, `results/README.md`, `legacy/README.md`, `audit/README.md`, `audit/reports/KNOWN_AUDIT_FINDINGS.md` | Documentation |
| `reproducibility/run_all.sh` | Pipeline runner. Modes: analysis, figures, verify, experiments, exp3-smoke, `step:<name>`. It works in a workspace copy, logs the environment, stops at the first failure and compares with the supplied outputs. |
| `reproducibility/verify_checksums.py` | Checks the 4 SHA-256 manifests; `--write` regenerates the release manifest |
| `reproducibility/verify_results.py` | Re-runs a01–a05 and `verify_v3` into a temporary directory and compares with the supplied outputs |
| `reproducibility/compare_outputs.py` | Byte comparison, then order-insensitive column comparison that reports host-measured columns separately |
| `reproducibility/environment.md`, `experiment_map.md` | Environment record; E1–E5 definitions |
| `results/SHA256SUMS_release.txt` | 60 entries (17 raw + 43 processed) |
| `tests/test_release.py` | 11 tests: seed reproducibility, split reproducibility, workload traces, portable figure sources, checksum helper, supplied v3 checksums, output comparison logic |
| `reproducibility/validation_runs/analysis_mode_final/` | Logs of the final validation run, with the repository path replaced by `<REPO>` |

### Moved or renamed (content unchanged)
- Analysis scripts moved from `experiment_code/experiments/` to `analysis/`.
- Superseded scripts and READMEs moved to `legacy/`.
- Historical results moved to `results/historical/`.
- Audit and revision reports moved to `audit/reports/` with `phase1_` and `v4_` prefixes.

The full list is in `REPOSITORY_PATH_MAP.csv`.

## C. Experiment reproducibility
All runs used `reproducibility/run_all.sh` in workspace copies (logs and comparisons in `reproducibility/validation_runs/`; for the four steps marked † the logs were not archived), on the recorded environment (Python 3.13.18, 2 cores). Outputs were compared with `compare_outputs.py`:
- **byte-identical**;
- **equivalent**: every deterministic column (counts, accuracies, modelled times, configurations, traces) identical after row alignment, with only row order and host wall-clock columns differing;
- **different**: none.

| Step | Wall time | Re-executed output | Result |
|---|---|---|---|
| `pilot` | 71 s | `pilot_hparams.csv` | Equivalent (validation accuracies identical; `host_seconds` differ) |
| `exp1_validation` | 105 s | `exp1_counts.csv`, `exp1_times.csv`, `exp1_eq9.csv` | `exp1_eq9` byte-identical; counts and times equivalent (row order from the process pool; host seconds) |
| `exp1_ablation` † | 3 s | `exp1_ablation.csv` | Byte-identical |
| `exp2_systems` † | 86 s | `exp2_des.csv`, `exp2_traces.json` | Byte-identical |
| `exp2_parallel_session` † | ~2 s | `exp2_des_parallel_session_v2.csv` | Byte-identical |
| `exp2_sensitivity_v3` † | 26 s | `exp2_sensitivity_v3.csv` | Byte-identical |
| `exp3_qkm_rerun` | 584 s | `exp3_qkm_v2.jsonl` (420 QKM runs) | Equivalent: all 25 deterministic columns identical (accuracies, C, counts, traces) |
| `exp3_qkm_timing_v3` | 587 s | `exp3_qkm_timing_v3.jsonl` (420 runs) | Equivalent: all 15 deterministic columns identical; host Gram times differ (median ratio 1.18, machine under concurrent load) |
| `exp3_symtune_v3` | 845 s | `exp3_symtune_v3.jsonl` (720 runs) | Equivalent: all 9 deterministic columns identical (candidate, hyper-parameters, accuracies, counts); host seconds differ |
| `exp3-smoke` (5 tasks of `exp3_ml`) | 9 s | 20 quantum rows (16 checkpoints + 4 final) and 32 classical rows | All identical to the corresponding production rows (`exp3_quantum_v3.jsonl`, `exp3_classical.jsonl`) |
| `analyse_v3` (in analysis mode) | — | derived `exp3_quantum_v3.jsonl` | Byte-identical |
| **Not re-executed** | | `exp3_ml.py` full run (`exp3_quantum.jsonl`, `exp3_classical.jsonl`); `build_exp3_v2.py` | The full E3 run takes many hours on 2 cores. `build_exp3_v2` is a deterministic merge of supplied raw files. Only the smoke subset of E3 was re-executed. |

**Analysis pipeline.** `run_all.sh analysis` runs 14 analysis steps plus figures, tables and macros (2 min 43 s). It regenerated **72/72** compared files byte-identically: all processed files, all tables, `results_macros.tex` and the figure source notes.

**Conclusion.** Every re-executed experiment reproduces the supplied raw outputs in all deterministic content. **This does not show that the full E3 grid reproduces**, because it was not re-run, and it does not make host-measured timings reproducible across machines.

## D. Test results (actual counts, final run)
| Check | Result |
|---|---|
| `pytest -q` | **66 passed**, 0 failed, 0 skipped, 2 warnings (SciPy COBYLA MAXFUN notices in deliberately small-budget tests); 1.5 s |
| Breakdown | `test_core.py` 44, `test_audit_v4.py` 11, `test_release.py` 11 |
| Coverage | **Not measured**: `coverage` is not installed and the network is off |
| `verify_checksums.py` | ALL CHECKSUMS OK: v3 raw 4/4, v1 11/11, v2 14/14, release 60/60 |
| `verify_results.py` | ALL CHECKS PASSED: a03 84/84, a04 74/74, a05 38/38 macros match (196 in total); a01, a02 and verify_v3 JSON identical to supplied; 23/23 boolean self-checks True |
| `run_all.sh verify` | All 7 steps ok (9.7 s); every fresh audit output byte-identical to `audit/outputs/` |
| Editable install (`pip install -e . --no-build-isolation --no-deps`, throwaway venv) | Succeeded; `import hqcml` works from outside the repository. A dependency-resolving install was not tested because the network is off. |
| `environment.yml` | Not resolved with conda (not available) |
| `CITATION.cff` | Parses as YAML. Schema validation (`cffconvert`) was not run because the tool is unavailable offline. |

## E. Result integrity
- **Frozen raw data.** All supplied raw files match their manifests: v3 4/4, v1 11/11, v2 14/14, release 60/60. No raw or processed file was edited, regenerated in place or removed.
- **Historical outputs.** v1/v2 raw and processed outputs, the v2 figures and the old reports are kept unchanged in `results/historical/`. `numbers_registry_v4.py` still reads them for the "corrections" macros.
- **Traceability matrix** (`audit/traceability/result_traceability_matrix.csv`):

  | | Count |
  |---|---|
  | Rows | 359 (350 macros + 9 tables) |
  | Independently verified | 204 |
  | Pipeline-generated, not independently recomputed | 155 |
  | Verified with minor discrepancy | 0 |
  | Not verified / requires investigation | 0 |

  Of the numbers in the running text, 161 of 213 are independently verified, including every number in the abstract. The independent recomputation found 196 matches and 0 discrepancies. Changes from the earlier 342 / 86 / 9 / 247 counts are explained in `KNOWN_AUDIT_FINDINGS.md` D12.
- **Personal data and secrets:**
  - No credentials, keys or tokens were found.
  - The corresponding author's institutional email (`thushara@tkmce.ac.in`) appears in `manuscript/p0_front.tex`, `revised_manuscript.tex` and the PDF. It is standard manuscript content, but its publication is an author decision (H5).
  - The `.source.txt` files in `results/historical/figures_v2_frozen/` contain absolute paths of the machine that generated them. They are kept unchanged as historical records; the paths are build-VM paths and contain no personal data.
- **Source project unchanged:** confirmed at the end of the work (425/425 file hashes identical to the pre-work list).

## F. Known limitations
Full details are in `SCIENTIFIC_ASSUMPTIONS_AND_LIMITATIONS.md` and `KNOWN_AUDIT_FINDINGS.md`.
1. **Simulation only.** No QPU was used, and all quantum execution times are DES outputs under assumed parameters. The DES vs Eq. (3) comparison is an internal consistency check, not empirical validation.
2. **Small study.** Three small datasets and 4 qubits, with a readout-only width sweep to 8. Seeds: 10–20.
3. **Fragile kernel result.** The QKM vs RBF-SVM significance depends on the Holm family; it is borderline on WBCD and Wine.
4. **Host timings are machine-dependent.** QKM host-time components (Table 12) and classical CPU costs (E5) will differ on other hardware. Re-runs here gave QKM Gram times up to about 18% higher under concurrent load.
5. **Partial re-execution.** The full E3 grid (`exp3_ml.py`) was not re-executed for this release.
6. **Untested environment variants.** Package versions of the v1/v2 runs were not recorded. Only the recorded v3/v4 environment was tested; conda and older package versions were not.
7. **Manuscript build.** The manuscript compiles only with a **stub** `elsarticle.cls`; the official Elsevier class is required for submission.
8. **Legacy scripts** are not runnable in this layout, by design.
9. **Audit independence.** The audit scripts are independent of the pipeline code but were written by the same AI system. They are not an independent human replication.

## G. Publication readiness
| Item | Status |
|---|---|
| Code organisation and packaging | **Ready** |
| Tests | **Ready** |
| Analysis reproducibility (raw → manuscript numbers) | **Ready** |
| Experiment reproducibility (E1, E2, E2-S, pilot, E3 QKM, QKM timing, symmetric tuning, E3 smoke) | **Ready**, with the full E3 run documented as not re-executed |
| Result traceability documentation | **Ready** |
| Licence | **Ready after author approval** (placeholder) |
| `CITATION.cff` | **Ready after author approval** (name split, ORCID, URL, DOI, licence) |
| Manuscript inclusion | **Ready after author approval** (H3, H5) |
| Data redistribution | **Not applicable**: datasets are loaded from scikit-learn; licence citation to be confirmed |
| Raw outputs on GitHub vs Zenodo | **Ready after author approval** (H4) |
| Open audit findings | **Ready after author approval** (re-confirm D3, D4, D9; confirm the D11 citation; open declarations, *[audit D5]*) |
| Overall | **Ready after author approval** |

## H. Author decisions required
These are left as documented placeholders; nothing was guessed.
1. **Licence.**
   - Choose the licences for code, results and manuscript, and replace `LICENSE`.
   - Add the licence to `pyproject.toml` and `CITATION.cff`.
   - Suggested, not applied: MIT or Apache-2.0 for code and CC-BY-4.0 for results, after checking institutional and funder rules.
2. **Historical v1/v2 results.** Keep them in the public repository (current state, 48 MB) or move them to the Zenodo archive only. They are needed to explain corrections and are read by the registry, so removing them would break `numbers_registry_v4.py` unless the archive is referenced.
3. **Manuscript source.**
   - Decide whether `manuscript/`, the PDF and the original pre-revision manuscript (`reports/source_manuscript.tex`, not included) should be public before or after acceptance.
   - Check the journal's preprint and sharing policy.
4. **GitHub vs Zenodo for raw outputs.** All 34 MB of raw outputs fit comfortably on GitHub. Zenodo gives a citable DOI for the data snapshot. The recommendation is both: GitHub for the code, plus a Zenodo release of the tagged repository.
5. **Author metadata.**
   - Confirm the given and family names, affiliations (copied from the manuscript) and ORCID iDs.
   - Decide whether the corresponding author's email should appear in the public repository.
6. **Unresolved audit findings.**
   - Re-confirm the primary Holm family (D3), BCa intervals (D4) and the complete-seed rule (D9).
   - Confirm the AbuGhanem citation (D11).
   - Complete CRediT roles, declarations and the AI-use statement, and compile with the official class (*[audit D5]*).

## I. Recommended publication sequence
1. **Author review** of this report, `KNOWN_AUDIT_FINDINGS.md`, `LICENSE`, `CITATION.cff` and the README. Make the §H decisions.
2. **Final validation** on a clean machine:
   - `pip install -r requirements.txt && pip install -e ".[plot,test]"`;
   - `pytest -q`;
   - `python reproducibility/verify_checksums.py`;
   - `reproducibility/run_all.sh`;
   - `reproducibility/run_all.sh verify`;
   - `python reproducibility/verify_results.py`.
3. **`git init`** and a first commit. Check `git status` against `.gitignore` (no `reproduction_workspace/`, caches or logs).
4. **Private upload** to a private GitHub repository.
5. **Fresh-clone test:** clone into a new directory and repeat step 2.
6. **Public release:** make the repository public and tag `v0.4.0` (or the version the authors choose).
7. **Zenodo DOI:** archive the tagged release, then add the DOI to `CITATION.cff`, the README and the manuscript.
8. **Data availability statement:** finalise it from `audit/reports/v4_data_availability_draft.md` with the repository URL and DOI.
