# Reproducibility package: resource-aware execution and evaluation of HQCML (FGCS submission, v4)

> **Status: not yet deposited.** This README is prepared for the public repository. No repository URL or DOI exists until the authors create one; none is claimed here.

## What this package contains
| Path | Content |
|---|---|
| `experiment_code/src/hqcml/` | NumPy state-vector and density-matrix simulator, circuits, VQC optimisers with instrumented circuit counting, quantum kernel, classical baselines, discrete-event simulator, analytical models, metrics and statistics |
| `experiment_code/experiments/` | Experiment scripts (E1–E5, sensitivity, symmetric tuning, QKM timing), analysis scripts, figure and table generators, number registry (`numbers_registry_v4.py`) |
| `experiment_code/configs/` | `device.json` (assumed timings, with provenance) and `optimisers.json` (pilot-selected hyperparameters) |
| `experiment_code/results/raw_v1_original/`, `raw_v2_frozen/` | Frozen raw outputs of earlier versions, with SHA-256 lists |
| `experiment_code/results/raw/` | Raw outputs used by the paper: v2 files byte-identical to the frozen copies, plus v3 runs (`SHA256SUMS_raw_v3.txt`) |
| `experiment_code/results/processed/` | Processed outputs (v4) |
| `experiment_code/figures/` | Vector figures, each with a `.source.txt` listing its inputs |
| `experiment_code/tests/` | 55 unit tests |
| `audit/` | Independent audit scripts a01–a06 and their outputs |
| `manuscript_build/` | LaTeX sources; `results_macros.tex` (every number in the paper); tables |
| `results_traceability.csv`, `result_traceability_matrix.csv` | Number → source file → script → verification status |

## Environment
- Python 3.13
- numpy 2.5.3, scipy 1.18.1, scikit-learn 1.9.1, pandas 3.0.5, matplotlib 3.11.2 (`environment.txt`)
- No quantum SDK, no GPU, no QPU

## Reproduce
```
pip install -r experiment_code/environment.txt
cd experiment_code && python -m pytest -q tests                 # 55 tests
./run_all_v4.sh                                                  # analyses, figures, tables, macros (~3 min)
./run_all_v4.sh --rerun-experiments                              # also re-executes the v3 experiments (~35 min, 2 cores)
cd ../audit/scripts && for s in a01* a02* a03* a04* a05* a06*; do python $s; done   # independent audit
cd ../../manuscript_build && python assemble.py && pdflatex revised_manuscript && bibtex revised_manuscript && pdflatex revised_manuscript && pdflatex revised_manuscript
```
Running the pipeline twice regenerates `results_macros.tex` byte for byte.

## Provenance labels used in the paper
| Label | Meaning |
|---|---|
| Analytical | from equations |
| Instrumented | counted by the executor |
| Simulated | circuits simulated with finite shots |
| Modelled | DES under assumed parameters; **not QPU measurements** |
| Host-measured | wall-clock time of classical code on the 2-core host |

## Datasets
Public datasets:
- UCI Breast Cancer Wisconsin (Diagnostic)
- UCI Wine
- UCI Optical Recognition of Handwritten Digits

All are loaded through scikit-learn; no data files are redistributed.

## AI assistance
The code, experiments, analyses, audit and parts of the manuscript were produced with an AI system (Claude, Anthropic) under the authors' direction. All scripts and outputs are included so that every step can be inspected and re-run.

## Licence
To be chosen by the authors (for example MIT for code and CC-BY 4.0 for data).
