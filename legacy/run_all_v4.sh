#!/bin/sh
# Regenerates every v4 output. Raw outputs of v1, v2 and v3 are never written (checksums: results/raw_v1_original/,
# results/raw_v2_frozen/, results/SHA256SUMS_raw_v3.txt). Phase-2 v4 changes need NO new experiment runs:
#   BCa intervals, primary Holm family, complete-seed rule in E4, audit-driven macros.
set -e
cd "$(dirname "$0")/experiments"
if [ "$1" = "--rerun-experiments" ]; then        # optional: re-execute the v3 experiments (~35 min on 2 cores)
  python exp3_symtune_v3.py; python exp3_qkm_timing_v3.py; python exp2_sensitivity_v3.py
fi
python analyse_sensitivity_v3.py
python analyse_v3.py               # rebuilds DERIVED results/raw/exp3_quantum_v3.jsonl (byte-identical) and v3 analyses
python analyse_exp3.py             # E3 summaries: BCa (v4), percentile and t intervals; primary/secondary Holm families
python exp4_exp5.py                # E4 (complete-seed candidates) and E5
python make_figures_v3.py
python make_tables_v3.py
python make_table_sens_v3.py
python numbers_registry_v4.py      # -> ../manuscript_build/results_macros.tex, ../results_traceability.csv
python verify_v3.py
cd ..; python -m pytest -q tests
# Independent audit (separate code): ../audit/scripts/a01..a06 (run from that folder, in order)
