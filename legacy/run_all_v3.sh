#!/bin/sh
# Regenerates every v3 output from scratch. Original v1 and v2 outputs are kept in results/*_v1_original and
# results/*_v2_frozen and are never written. Approximate runtimes on a 2-core host in brackets.
set -e
cd "$(dirname "$0")/experiments"
python exp3_symtune_v3.py          # [~25 min] 720 VQC runs, symmetric tuning   -> results/raw/exp3_symtune_v3.jsonl
python exp3_qkm_timing_v3.py       # [~8 min]  420 QKM reruns, split timing      -> results/raw/exp3_qkm_timing_v3.jsonl
python exp2_sensitivity_v3.py      # [<1 min]  8640 DES runs                     -> results/raw/exp2_sensitivity_v3.csv
python analyse_sensitivity_v3.py   # sensitivity tables
python analyse_v3.py               # builds results/raw/exp3_quantum_v3.jsonl (DERIVED: v2 rows + corrected QKM host times),
                                   # accounting, symmetric-tuning tests, seed subsampling, reproduction checks
python analyse_exp3.py             # E3 summaries with bootstrap CIs
python exp4_exp5.py                # E4/E5 incl. covariance-aware sigma and resolved_v3
python make_figures_v3.py
python make_tables_v3.py
python make_table_sens_v3.py
python numbers_registry_v3.py      # -> manuscript_build/results_macros.tex and results_traceability.csv
python verify_v3.py                # independent checks -> reports/verify_v3.json
