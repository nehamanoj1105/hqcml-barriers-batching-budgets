# Stage-by-stage execution reports

Every result below was produced by executing the named script. The audit (`reports/audit_report.json`) recomputes the headline values from the raw files.

## Stage 1: Manuscript analysis
- **Implemented:** `reports/01_manuscript_mapping.md`. It lists the preserved definitions, maps each experiment to an RQ, equation and contribution, records 9 ambiguities with the convention adopted for each, and notes the environment limits.
- **Executed:** none (document analysis).
- **Validation:** passed. No manuscript equation was modified.

## Stage 2: Simulation architecture
- **Implemented** (`src/hqcml/`):
  - `simulator`, `circuits`, `vqc`, `kernel`, `data`, `baselines`
  - `analytic`: manuscript equations, unchanged
  - `des`: independent event engine
  - `workload`, `metrics`, `plotting`
  - configs: `configs/device.json`, `configs/optimisers.json`
- **Limitation:** PennyLane, Qiskit and SimPy were unavailable and installs were blocked, so everything was written from scratch.

## Stage 3: Unit tests
- **Executed:** `pytest tests` → 44 passed (`reports/logs/stage3_pytest.log`). Re-run after the final changes: 44 passed.
- **Validation:** passed.

## Stage 4: Pilot and Experiment 1
- **Executed:**
  - `pilot.py` (validation-only, seeds 900–902)
  - `exp1_validation.py`: 1,296 optimiser runs, 16 kernel runs, 72,960 DES runs
  - `exp1_ablation.py`, `analyse_exp1.py`
- **Results:** see `06_rq_mapping.md`, RQ1. COBYLA a-priori counts are not upper bounds: SciPy raises maxfun to P + 2, and runs can stop early.
- **Change after the run:** the DES queue was changed from list to deque (performance only). Re-execution of E1 samples in the audit gave identical results.
- **Validation:** passed.

## Stage 5: Experiment 2
- **Executed:** `exp2_systems.py` (28,320 DES runs, executed traces) and `analyse_exp2.py`.
- **Limitations:**
  - SPSA and COBYLA have identical traces, so their DES results are identical.
  - The parallel strategy did not use a session.
- **Validation:** passed.

## Stage 6: Experiment 3
- **Executed:** `exp3_ml.py`: 1,980 tasks, 0 errors, 35 minutes on 2 cores; then `analyse_exp3.py`.
- **Limitations:**
  - Wilcoxon + Holm cannot reach significance with 10 seeds across 162 tests. Paired-t + Holm results are reported and labelled.
  - Tuning is asymmetric between quantum and classical models.
  - Noisy runs are at n = 4 only.
- **Validation:** passed.

## Stage 7: Experiments 4–5
- **Executed:** `exp4_exp5.py`.
- **Bug fixed:** the final row duplicated a checkpoint row at the same iteration; rows are now deduplicated.
- **Corrections to the interim chat report:**
  - R_QC was computed for **480** cells (4 quantum × 4 classical × 5 × 2 cost definitions × 3 datasets), not 360.
  - The cheapest PS configuration needs **3.4 × 10⁵** shots, not 4 × 10⁵.
- **Validation:** passed. A re-run gives bit-identical outputs.

## Stage 8: Figures and statistics
- **Executed:** `make_figures.py` (10 figures, PNG + PDF, each with a `.source.txt` provenance sidecar) and `stats_report.py` → `07_statistics_report.md`.
- **Palette:** checked with the colour-palette validator. Every check passes; the contrast warning is relieved by markers, legends and the tables.

## Stage 9: Documentation
- README, `02_methodology.md`, `03_threats_to_validity.md`, `04_results_section.tex`, `06_rq_mapping.md`.
- The results section compiles inside a copy of the manuscript with no undefined references.

## Stage 10: Audit and reproducibility
- **Executed:** `audit.py`.
  - Re-executed E1 points: counts and DES times identical.
  - Re-executed 40 E2 key rows: identical.
  - Re-executed E3 runs (3 VQC optimisers × 2 seeds, 2 QKM runs, 1 classical seed): identical. QKM accuracy matched to 1e-12, the precision of the JSON float round-trip.
  - All headline numbers recomputed from raw files; all 10 figures' source files exist; SHA-256 checksums of the raw files recorded.
- **Validation:** passed.
