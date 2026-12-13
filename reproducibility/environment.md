# Computational environment

## Recorded environment (v3 runs, v4 analyses, release validation)
| Item | Value |
|---|---|
| OS | Linux x86_64 (cloud VM) |
| CPU | 2 cores; no GPU |
| Python | 3.13.18 |
| numpy | 2.5.3 |
| scipy | 1.18.1 (COBYLA is SciPy's PRIMA implementation) |
| scikit-learn | 1.9.1 |
| pandas | 3.0.5 |
| matplotlib | 3.11.2 (figures only) |
| pytest | 9.1.1 (tests only) |
| Quantum SDK | **none**. The simulator is pure NumPy (`src/hqcml/simulator.py`). |
| Quantum hardware | **none** |
| LaTeX (manuscript preview only) | pdfTeX 3.141592653-2.6-1.40.25 (TeX Live 2023), with a **stub** `elsarticle.cls`. The journal class must be substituted for submission. |

These values come from the running interpreter (`python -V`, `<pkg>.__version__`) and from `environment.txt`. Each `run_all.sh` run writes the environment it actually used to `reproducibility/logs/<run>/environment.txt`.

**Earlier versions.** The package versions of the earlier v1/v2 experiment runs were **not recorded**. The v1 raw outputs used by the manuscript were regenerated in this environment for the steps listed in `FINAL_GITHUB_READINESS_REPORT.md` §C, and agree with the supplied files. That shows the current environment reproduces those outputs. It does not show which versions were originally used.

## Files
- `requirements.txt`: exact pins of the recorded environment.
- `pyproject.toml`: the package. Required runtime dependencies are numpy, scipy, scikit-learn and pandas. The extras are `plot` (matplotlib), `test` (pytest) and `dev` (both). The lower bounds are the tested versions; older versions are untested, not known to fail.
- `environment.yml`: conda variant. **It was not resolved or tested with conda.**
- `environment.txt`: the environment record of the original project, kept unchanged apart from a clarified header.

## Determinism
- **Seeds.** Every experiment seeds NumPy explicitly: per-run seeds for data splits, shot sampling, optimisers and the DES. Pool workers receive their seeds through task arguments.
- **Row order.** Outputs of scripts that use `multiprocessing.Pool.imap_unordered` (`exp1_validation`, `exp3_*`) are written in completion order, so row order is **not** deterministic. Use `reproducibility/compare_outputs.py`, which aligns rows before comparing.
- **Host timings.** Columns containing `host` or `seconds_measured` are wall-clock measurements on the host, and they vary from run to run and machine to machine. Two manuscript items depend on them: the QKM host-time components (Table 12) and the classical CPU costs used in E5. Re-running on different hardware will change these values. It will not change counts, accuracies or modelled times.
- **BLAS threads.** Results were produced with default BLAS threading on 2 cores. The simulator's numerical outputs (expectation values computed before sampling) agree with a reference to about 1e-15. Binomial sampling uses seeded generators, so these outputs do not depend on the number of threads.
