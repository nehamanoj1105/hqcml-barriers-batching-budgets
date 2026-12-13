#!/usr/bin/env bash
# HQCML reproduction pipeline (production scripts only).
#
# By default everything runs in a SCRATCH COPY of the repository (reproduction_workspace/<timestamp>/), so the
# supplied results are never overwritten and outputs of different versions are never mixed. The workspace
# outputs are then compared with the supplied outputs (reproducibility/compare_outputs.py).
#
# Usage:
#   reproducibility/run_all.sh [MODE] [--dry-run] [--in-place] [--keep-going]
# MODES
#   analysis      (default) re-run all analyses, figures, tables and manuscript macros from the SUPPLIED raw
#                 outputs, then compare with the supplied processed outputs, tables and macros   (~3-5 min)
#   figures       only figures, tables and macros (from the supplied processed outputs)
#   verify        checksums + pipeline self-check (verify_v3) + independent audit a01-a05 (outputs to the
#                 workspace) + traceability matrix                                                 (~5 min)
#   experiments   re-execute the experiments from scratch into the workspace (results/raw emptied first),
#                 then run the analyses and compare raw and processed outputs. EXPENSIVE: many hours on a
#                 2-core machine (E3 dominates). Not fully executed for this release.
#   exp3-smoke    5-task E3 smoke run (exp3_ml.py smoke) in the workspace                        (~1 min)
#   step:<name>   run a single production step by name (see STEPS below), e.g. step:exp4_exp5
# OPTIONS
#   --dry-run     print the steps and exit
#   --in-place    run in the repository itself (overwrites results/processed, figures, tables, macros)
#   --keep-going  continue after a failed step (default: stop at the first failure)
set -u
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
MODE="analysis"; DRY=0; INPLACE=0; KEEP=0
for a in "$@"; do
  case "$a" in
    --dry-run) DRY=1 ;; --in-place) INPLACE=1 ;; --keep-going) KEEP=1 ;;
    analysis|figures|verify|experiments|exp3-smoke|step:*) MODE="$a" ;;
    -h|--help) sed -n '2,30p' "$0"; exit 0 ;;
    *) echo "unknown argument: $a"; exit 2 ;;
  esac
done

# ---- production steps (order = dependency order; see reproducibility/experiment_map.md) ----
EXPERIMENT_STEPS=(
  "experiments/pilot.py"                 # E3 pilot -> results/raw/pilot_hparams.csv (configs/optimisers.json was set from it manually)
  "experiments/exp1_validation.py"       # E1 counts and times
  "experiments/exp1_ablation.py"         # E1 ablation
  "experiments/exp2_systems.py"          # E2 strategy grid + executed traces
  "experiments/exp2_parallel_session.py" # E2 async+session strategy
  "experiments/exp2_sensitivity_v3.py"   # E2 sensitivity grid (assumed parameters)
  "experiments/exp3_ml.py"               # E3 VQC/QKM conditions + classical baselines (LONG)
  "experiments/exp3_qkm_rerun.py"        # E3 QKM with stratified subsampling (v2)
  "experiments/build_exp3_v2.py"         # assemble exp3_quantum_v2.jsonl
  "experiments/exp3_qkm_timing_v3.py"    # E3 QKM split timing/counts (v3)
  "experiments/exp3_symtune_v3.py"       # E3 symmetric tuning (v3)
)
ANALYSIS_STEPS=(
  "analysis/analyse_exp1.py"
  "analysis/analyse_exp2.py"
  "analysis/analyse_exp2_v2.py"
  "analysis/model_extensions_v2.py"
  "analysis/analyse_sensitivity_v3.py"
  "analysis/analyse_v3.py"               # also rebuilds the DERIVED results/raw/exp3_quantum_v3.jsonl
  "analysis/analyse_exp3.py"
  "analysis/analyse_exp3_width_v2.py"
  "analysis/exp4_exp5.py"                # E4 and E5
)
FIGTAB_STEPS=(
  "analysis/make_figures_v3.py"
  "analysis/make_tables_v3.py"
  "analysis/make_table_sens_v3.py"
  "analysis/verify_v3.py"                # pipeline self-check (NOT independent); writes audit/outputs/verify_v3.json
  "analysis/numbers_registry_v4.py"      # manuscript/results_macros.tex + audit/traceability/results_traceability.csv (reads verify_v3.json)
)

case "$MODE" in
  analysis)    STEPS=("${ANALYSIS_STEPS[@]}" "${FIGTAB_STEPS[@]}") ;;
  figures)     STEPS=("${FIGTAB_STEPS[@]}") ;;
  experiments) STEPS=("${EXPERIMENT_STEPS[@]}" "${ANALYSIS_STEPS[@]}" "${FIGTAB_STEPS[@]}") ;;
  exp3-smoke)  STEPS=("experiments/exp3_ml.py smoke") ;;
  verify)      STEPS=("reproducibility/verify_checksums.py" "analysis/verify_v3.py"
                      "audit/scripts/a01_simulator_reference_check.py" "audit/scripts/a02_independent_recompute.py"
                      "audit/scripts/a03_macro_crosscheck.py" "audit/scripts/a04_extended_recompute.py"
                      "audit/scripts/a05_remaining_recompute.py") ;;
  step:*)      NAME="${MODE#step:}"; STEPS=()
               for s in "${EXPERIMENT_STEPS[@]}" "${ANALYSIS_STEPS[@]}" "${FIGTAB_STEPS[@]}"; do
                 [[ "$(basename "${s%% *}" .py)" == "$NAME" ]] && STEPS=("$s"); done
               [[ ${#STEPS[@]} -eq 0 ]] && { echo "no production step named $NAME"; exit 2; } ;;
esac

if [[ $DRY -eq 1 ]]; then
  echo "mode: $MODE   in-place: $INPLACE"; printf '  %s\n' "${STEPS[@]}"; exit 0
fi

TS="$(date -u +%Y%m%dT%H%M%SZ)"
if [[ $INPLACE -eq 1 ]]; then
  WS="$REPO"
else
  WS="$REPO/reproduction_workspace/$TS"; mkdir -p "$WS"
  # copy code, configs, supplied results and manuscript sources (not previous workspaces, not .git)
  for d in src experiments analysis configs results manuscript audit tests reproducibility; do cp -r "$REPO/$d" "$WS/"; done
  cp "$REPO/pyproject.toml" "$WS/" 2>/dev/null || true
  if [[ "$MODE" == "experiments" ]]; then
    rm -rf "$WS/results/raw"; mkdir -p "$WS/results/raw"     # start experiments from an empty raw directory
  fi
  [[ "$MODE" == "verify" ]] && export HQCML_AUDIT_OUT="$WS/audit/outputs_verify"
fi
LOG="$WS/reproducibility/logs/run_$TS"; mkdir -p "$LOG"
{
  echo "mode=$MODE in_place=$INPLACE workspace=$WS"
  echo "start_utc=$(date -u +%FT%TZ)"
  python --version 2>&1
  python -c "import numpy,scipy,sklearn,pandas,matplotlib;print('numpy',numpy.__version__,'scipy',scipy.__version__,'sklearn',sklearn.__version__,'pandas',pandas.__version__,'matplotlib',matplotlib.__version__)" 2>&1
  uname -a
} > "$LOG/environment.txt"
cat "$LOG/environment.txt"

STATUS=0
cd "$WS"
for s in "${STEPS[@]}"; do
  echo "=== $(date -u +%T) RUN $s"
  if python $s > "$LOG/$(basename "${s%% *}" .py).log" 2>&1; then
    echo "    ok"
  else
    rc=$?; STATUS=$rc
    echo "!!! FAILED: $s (exit $rc). Last lines of $LOG/$(basename "${s%% *}" .py).log:"
    tail -15 "$LOG/$(basename "${s%% *}" .py).log"
    [[ $KEEP -eq 1 ]] || { echo "end_utc=$(date -u +%FT%TZ) exit=$rc failed_step=$s" >> "$LOG/environment.txt"; exit $rc; }
  fi
done

# copy regenerated figures and tables into the manuscript / results mirrors (workspace or in-place)
if [[ "$MODE" == "analysis" || "$MODE" == "figures" || "$MODE" == "experiments" ]]; then
  cp results/figures/*.pdf manuscript/figures/ && cp manuscript/tables/* results/tables/
fi

if [[ $INPLACE -eq 0 ]]; then
  case "$MODE" in
    analysis|figures) python "$REPO/reproducibility/compare_outputs.py" "$WS" --scope analysis | tee "$LOG/compare.txt" ;;
    experiments)      python "$REPO/reproducibility/compare_outputs.py" "$WS" --scope experiments | tee "$LOG/compare_raw.txt"
                      python "$REPO/reproducibility/compare_outputs.py" "$WS" --scope analysis | tee "$LOG/compare.txt" ;;
  esac
fi
echo "end_utc=$(date -u +%FT%TZ) exit=$STATUS" >> "$LOG/environment.txt"
echo "logs: $LOG"
exit $STATUS
