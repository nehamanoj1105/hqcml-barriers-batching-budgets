# Validation runs recorded during release preparation (2026-12-11)

Logs of runs made with `reproducibility/run_all.sh` on the recorded environment (Python 3.13.18, 2 cores).
Absolute paths were replaced by `<REPO>` (repository root), `<SCRATCH>` (scratch directory holding moved
workspaces) and `<WORKDIR>`; nothing else in the logs was edited.

| Folder / file | Run | Outcome |
|---|---|---|
| `analysis_mode_final/` | `run_all.sh analysis` (14 analysis steps, 2 min 43 s) | `compare.txt`: 72/72 compared files byte-identical |
| `verify_mode_console.log` | `run_all.sh verify` | all steps ok; checksums 4/11/14/60 OK; fresh audit outputs byte-identical to `audit/outputs/` |
| `experiment_reruns/` | `run_all.sh step:<name>` for pilot, exp1_validation, exp3_qkm_rerun, exp3_qkm_timing_v3, exp3_symtune_v3; `exp3-smoke` | `summary.txt` (exit codes, seconds); `compare_<step>.txt` (output of `compare_outputs.py --scope experiments`) |

Earlier step runs (`exp1_ablation`, `exp2_systems`, `exp2_parallel_session`, `exp2_sensitivity_v3`; all
byte-identical) were made in the same session but their workspaces were removed before logs were archived;
their outcome is reported in `FINAL_GITHUB_READINESS_REPORT.md` §C without log files. Re-run them with
`reproducibility/run_all.sh step:<name>` to regenerate the evidence.

Note on `compare_<step>.txt`: in step mode the workspace starts as a full copy of `results/raw/`, so files not
written by the step are trivially byte-identical. The informative lines are those for the step's own outputs.
