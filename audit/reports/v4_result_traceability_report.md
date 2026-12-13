# Result traceability report (v4)

The matrix is in `result_traceability_matrix.csv`: 359 rows, covering the 350 registered number macros and 9 data tables. It is built by `audit/scripts/a06_build_traceability_matrix.py`.

Each row gives:
- the manuscript location, and whether the number is cited in the text;
- the reported value;
- the source output file and the source code;
- the calculation;
- the experiment, the seeds and the statistical procedure;
- the verification status and the evidence for it.

## Status summary

| Status | All rows (359) | Numbers cited in the text (213) |
|---|---|---|
| Verified: independent recomputation matches | 204 (incl. 8 tables) | 161 |
| Not independently verified: produced by the deterministic v4 pipeline, not separately recomputed | 155 (incl. 1 table) | 52 |
| Verified with minor discrepancy | 0. The 9 Phase-1 cases were corrected in the text (see `modification_tracking_sheet.csv`). | 0 |
| Incorrect | 0 | 0 |
| Requires rerun | 0 | 0 |

Every number in the abstract and highlights is verified.

## In-text numbers not independently recomputed (52)
| Group | Numbers |
|---|---|
| Model-extension statistics | `ExtA*`, `ExtB*`, `EqNine*` |
| Overhead shares | `EtwoOvh*` |
| Factor-effect counts and d_z ranges of the sweeps | `Fac*` |
| Width comparison | `Wqkm*`, `Wcls*` |
| Matched-budget tests and classical curve | `MBtests`, `MBpmin`, `MBclass*` |
| Some R_QC uncertainty summaries | `RQCboot*`, `RQCdefSpread*`, `RQCvarAcc` |
| Seed-subsampling fractions | `Seed*` |
| Sensitivity Eq. (3)/(4) error values | `SensEq*` |
| Other | `SymGainSig`, `VerCorr`, `TshotQKM`, `EoneLoadShare`, `KeyPmaxSig`, `AuditChecked`, `AuditMismatch` |

Each of these is produced deterministically by `numbers_registry_v4.py` from the source named in the matrix. Rerunning the whole pipeline reproduced `results_macros.tex` byte for byte. None of them appears in the abstract or the conclusions' headline findings.

## Required quantities: coverage
| Quantity | Status |
|---|---|
| Circuits, shots, iterations, barriers, circuits per barrier | Verified |
| Execution time | Verified |
| MAPE | Verified; definitions now stated |
| Batching and parallel-worker speed-ups | Verified |
| Session speed-up | Verified (`EtwoSessMin`/`EtwoSessMax`) |
| Queueing delay | Verified in key-comparison times; queue shares in overhead shares not recomputed |
| Classification accuracy and intervals | Verified, including BCa endpoints |
| Statistical tests, Holm p-values, effect sizes | Verified for E2, the E3 primary/secondary families, symmetric tuning and sensitivity |
| Matched-budget performance | Verified (15/15 cells) |
| R_QC values | Verified (cells, correlation, range, rankings, σ ranges) |
| Scaling elasticities | Verified (values, counts, resolved counts by path) |
