# audit/: independent recomputation, reports and traceability

## What "independent" means here
- **The audit scripts are separate from the pipeline.** `scripts/a01`–`a05` were written separately from the analysis pipeline and do **not** import the project's analysis or metrics code. Specifically:
  - `a01` imports only the simulator and circuit functions under test;
  - `a02` imports `hqcml.data` (split sizes) and `hqcml.des` (circularity probe).
- **What they recompute from.** They recompute manuscript values from the raw files. When a number cannot be derived from raw data, they read the processed file named in its traceability record and recompute the statistic rather than copying it (`a04`).
- **Limits.** The scripts were written by the same AI system that wrote the pipeline. This is independent recomputation from recorded data. It is **not** an independent human replication, and it does **not** re-execute the experiments; experiment re-execution is reported separately in `FINAL_GITHUB_READINESS_REPORT.md` §C.

## Contents
| Path | Content |
|---|---|
| `scripts/a01_simulator_reference_check.py` | Simulator vs a full-unitary reference (gates, VQC expectations, kernel fidelity, noise channel) |
| `scripts/a02_independent_recompute.py` | Headline E1–E5 values from raw files; DES circularity probe |
| `scripts/a03_macro_crosscheck.py` | Selected manuscript macros recomputed and compared with `manuscript/results_macros.tex` |
| `scripts/a04_extended_recompute.py` | Further in-text numbers (Phase 2) |
| `scripts/a05_remaining_recompute.py` | Further in-text numbers after the v4 revision (Phase 5) |
| `scripts/a06_build_traceability_matrix.py` | Builds `traceability/result_traceability_matrix.csv` from the registry and the a03–a05 cross-checks |
| `outputs/` | Outputs of a01–a05 as supplied (v4), plus `verify_v3.json` and `analyse_v3_checks.json` (pipeline-internal consistency checks) and the Phase-1 matrix `phase1_result_traceability_matrix.csv` |
| `traceability/results_traceability.csv` | Pipeline registry: every manuscript macro → value, source file, script, calculation (written by `analysis/numbers_registry_v4.py`) |
| `traceability/result_traceability_matrix.csv` | 359 rows with status `Independently verified` / `Verified with minor discrepancy` / `Pipeline-generated, not independently recomputed` / `Not verified` / `Requires investigation` |
| `reports/KNOWN_AUDIT_FINDINGS.md` | Findings D1–D12 and their status. **Start here.** |
| `reports/phase1_*` | Phase-1 audit of the v3 state (findings numbered D1–D18 in the technical report) |
| `reports/v4_*` | Reports of the v4 revision (changes, reviewer-style reports, unresolved issues, author action items, data-availability draft) |
| `reports/fgcs_citation_candidates.md` | FGCS literature candidates, verified during the audit |

The `phase1_*` and `v4_*` reports describe the original project layout (for example `experiment_code/experiments/`). `REPOSITORY_PATH_MAP.csv` in the repository root maps those paths to this repository.

## Running
```bash
reproducibility/run_all.sh verify       # in a workspace copy; audit outputs go to the workspace, not to audit/outputs
python reproducibility/verify_results.py   # runs a01–a05 into a temporary directory, compares with audit/outputs and summarises
```
Each script writes to `$HQCML_AUDIT_OUT` (default `audit/outputs`).
