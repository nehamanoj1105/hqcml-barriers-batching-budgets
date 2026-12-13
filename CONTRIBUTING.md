# Contributing

This repository accompanies a research manuscript. Its main purpose is to make the reported results
traceable and reproducible. The authors welcome reports of errors and reproducibility problems.
Whether pull requests are accepted will be decided once the repository is public.

## Reporting a problem
Open an issue that includes:
- the command you ran (for example `reproducibility/run_all.sh analysis`);
- the log directory it printed, or the last 30 lines of the failing log;
- your environment: `python -V`, plus the package versions from `reproducibility/logs/<run>/environment.txt`;
- for a numerical discrepancy, the file, the column or macro, the expected and obtained values, and the output of `python reproducibility/compare_outputs.py <workspace>`.

## Ground rules for changes
1. **Frozen outputs are never edited.** The following must not be changed:
   - `results/raw/`;
   - `results/historical/`;
   - files listed in `results/SHA256SUMS_*.txt` and `results/historical/*/SHA256SUMS.txt`.

   New experiment runs go into new, versioned files, with a recorded reason and a new checksum manifest.
2. **No silent methodological change.** Changes to any of the following must be listed in `CHANGELOG.md`, with their effect on every affected manuscript number:
   - algorithms;
   - hyper-parameters (`configs/`);
   - seeds;
   - statistical procedures (families, tests, interval methods);
   - experiment definitions.
3. **Every reported number comes from code.** Manuscript numbers are macros written by `analysis/numbers_registry_v4.py`; do not type numbers into the `.tex` files. A new number needs:
   - a registry entry;
   - a row in the traceability files (rebuild with `audit/scripts/a06_build_traceability_matrix.py`);
   - an independent check, where feasible.
4. **Tests must pass without being weakened.** Run `pytest -q` and `python reproducibility/verify_checksums.py`. A failing test is fixed in the code or explained, never deleted or loosened to pass.
5. **Run in a workspace.** Use `reproducibility/run_all.sh`, which works in a copy. Use `--in-place` only when you intend to replace supplied outputs, and record why.
6. **Claims stay within scope.** This project uses simulation and modelled timings only. Do not add claims of execution on quantum hardware or of quantum advantage. Do not describe internal consistency checks as empirical validation.

## Style
- Python 3.13 with numpy, scipy, scikit-learn and pandas.
- Plotting code is confined to `src/hqcml/plotting.py` and `analysis/make_figures_v3.py`.
- Keep functions deterministic given explicit seeds.
