# Revision v2 run order (supersedes README.md where they differ)
Original v1 project: ../../hqcml_exp (untouched). v1 raw/processed frozen in results/raw_v1_original, results/processed_v1_original.
```
python -m pytest tests -q
python experiments/exp3_qkm_rerun.py          # re-executes all QKM tasks (stratified)
python experiments/build_exp3_v2.py           # -> results/raw/exp3_quantum_v2.jsonl
python experiments/analyse_exp3.py
python experiments/analyse_exp3_width_v2.py
python experiments/exp2_parallel_session_v2.py
python experiments/analyse_exp2_v2.py         # paired tests (Issue 1)
python experiments/model_extensions_v2.py     # Eqs. 4-5 vs DES
python experiments/exp4_exp5.py               # checkpoint semantics (Issue 3), inference accounting (Issue 5)
python experiments/make_figures_v2.py
python experiments/make_tables.py             # -> ../revised_tables
python experiments/numbers_registry.py        # -> ../manuscript_build/results_macros.tex, ../results_traceability.csv
python experiments/audit.py                   # sample-based re-execution -> reports/audit_report_v2.json
```
Compile the manuscript from ../manuscript_build (pdflatex, bibtex, pdflatex x2).
