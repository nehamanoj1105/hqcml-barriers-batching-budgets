# legacy/: superseded scripts (provenance only)

These files come from earlier project versions (v1–v3). They are kept so that the history of every number can be followed. **They are not part of the current pipeline.** `reproducibility/run_all.sh` never calls them, and several write to paths of the old project layout (`../manuscript_build`, `../revised_tables`, `reports/`, `figures/`) that do not exist in this repository. **Do not run them from here.**

| File | Version | Superseded by |
|---|---|---|
| `make_figures.py` | v1 | `analysis/make_figures_v3.py` |
| `make_figures_v2.py` | v2 | `analysis/make_figures_v3.py` |
| `make_tables.py` | v2 | `analysis/make_tables_v3.py`, `make_table_sens_v3.py` |
| `numbers_registry.py` | v2 | `analysis/numbers_registry_v4.py` |
| `numbers_registry_v3.py` | v3 | `analysis/numbers_registry_v4.py` |
| `stats_report.py` | v1 | `results/processed/*tests*.csv` and the manuscript statistics section; output in `results/historical/reports/07_statistics_report.md` |
| `audit.py` | v1 ("Stage 10" self-audit) | `audit/scripts/a01`–`a06`; its outputs are `results/historical/reports/audit_report*.json` |
| `run_all_v3.sh`, `run_all_v4.sh` | v3, v4 | `reproducibility/run_all.sh`. They show the exact step order used to produce the v3 and v4 outputs. |
| `README_v2.md`, `README_v3.md` | v2, v3 | `README.md` |

The analysis logic of the current scripts was not changed during release preparation; only paths were changed (`FINAL_GITHUB_READINESS_REPORT.md` §B). The pipeline order in `run_all.sh` follows `run_all_v4.sh`, with two exceptions:
- `verify_v3` now runs before `numbers_registry_v4`, which reads its JSON output.
- The tests run as a separate command.
