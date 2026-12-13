# Technical audit report (final, v4)

This report combines the Phase 1 audit (findings D1–D18; full text in `audit/technical_audit_report.md`) with what each finding led to in Phases 2–5.

## 1. Bottom line
- **No implementation error** affecting any reported result was found, so no experiment had to be rerun.
- **Simulator.** It was verified against an independent full-unitary reference (maximum error 8.9e-16 over 36 VQC cases; kernel fidelity 4.4e-16).
- **Recomputation.** 196 registered result values, including every number in the abstract and all 15 Table 13 cells, were recomputed with code that shares nothing with the analysis pipeline. There were **0 value discrepancies** (a02–a05).
- **Problems found** were in interpretation, wording and statistical design:
  - an overstated sensitivity claim;
  - a circular model-vs-simulator comparison presented as empirical;
  - a mean labelled as a maximum;
  - a Holm family that mixed primary and secondary hypotheses;
  - percentile intervals at small n;
  - a survivor-biased candidate pool;
  - undocumented assumptions.
- All of these are fixed in v4.
- **Open:** four blocking author items, and the scientific limitation that there is no real-infrastructure validation (see `unresolved_issues.md`).

## 2. Findings and resolution

| ID | Severity | Finding | Resolution in v4 | Status |
|---|---|---|---|---|
| D1 | Critical | Abstract and highlight overstated sensitivity robustness | Exact per-conclusion statements in the abstract, highlights, Sec. 7.2, Sec. 8.1 and the conclusion | Resolved |
| D2 | Major | Eq. (3) vs DES error presented as empirical, although the comparison is circular by construction | Reframed as a consistency analysis; shared assumptions stated (Secs. 5.2, 7.1, 8.1) | Resolved |
| D3 | Major | "Up to 25.7%" was a mean | Mean and single-run maximum (45.4%) reported | Resolved |
| D4 | Major | Holm family of 48 decided the kernel conclusion | Primary family of 12 adopted; secondary family reported; borderline wording | Resolved (author-approved) |
| D5 | Critical (author) | Repository/DOI, CRediT, declarations, official class | Placeholders and markers in place; `author_action_items.md` | **Open, author action** |
| D6 | Moderate | Percentile bootstrap under-coverage | BCa (10⁵ resamples); percentile and t retained | Resolved (author-approved) |
| D7 | Moderate | COBYLA MAPE denominator and stopping cause | Both denominators reported; trust-region cause named | Resolved |
| D8 | Minor | Table 8 uses a-posteriori counts; DES t_shot is averaged over M settings | Stated in the caption and Sec. 5.2 | Resolved |
| D9 | Moderate | DES idealisations not stated | New assumptions paragraph and threats row | Resolved |
| D10 | Minor | Depolarising convention | Conversion stated | Resolved |
| D11 | Moderate | Unit-test gaps | 11 tests added (55 pass) | Resolved |
| D12 | Moderate | E4 incomplete-seed candidates | Complete-seed rule; Table 13 unchanged | Resolved (author-approved) |
| D13 | Moderate | COBYLA checkpoints are trial points | Stated, with the consequence | Resolved (incumbent-based sensitivity not run) |
| D14 | Minor | Fez source wording; arXiv citation | Wording corrected; published reference | Resolved |
| D15 | Minor | t_load scope | Stated in Table 4 | Resolved |
| D16 | Moderate | FGCS positioning; missing closest DES work | 3 FGCS references and iQuantum added; metadata fixed | Resolved (iQuantum volume and pages still to be added) |
| D17 | Minor | E1 kernel shots not recorded | Stated | Resolved |
| D18 | Minor | Stale equation numbers in test and figure file names | Not renamed (no content effect) | Open, cosmetic |

## 3. Audit artefacts
| File | Purpose |
|---|---|
| `audit/scripts/a01_simulator_reference_check.py` → `a01_*.json` | Simulator vs independent full-unitary reference |
| `a02_independent_recompute.py` → `a02_results.json` | Raw-file recomputation of the headline results, the E2/E3 tests, Table 13, R_QC, Ψ, sensitivity, and the DES identity |
| `a03_macro_crosscheck.py`, `a04_extended_recompute.py`, `a05_remaining_recompute.py` → `a0*_macro_crosscheck.csv` | 196 distinct macro values (84 + 74 + 38; no overlap) |
| `a06_build_traceability_matrix.py` → `result_traceability_matrix.csv` | Traceability matrix |

**Limitation of the audit:** it was performed by the same AI system that wrote the pipeline, using separately written code. It establishes correctness and consistency of the implementation; it is not an independent human replication.
