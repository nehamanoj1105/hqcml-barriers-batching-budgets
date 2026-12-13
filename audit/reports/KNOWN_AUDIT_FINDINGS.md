# Known audit findings (D1–D12): status in the release

**Numbering.** This file follows the D1–D12 numbering of the repository brief. The Phase-1 technical audit (`phase1_technical_audit_report.md`, table in §8) used a different numbering, given in brackets as *[audit Dx]*.

**State audited.** The **v4** state of the project, which is the one in this repository. Every statement below was checked against these sources:
- the code in `src/`, `analysis/` and `experiments/`;
- the processed outputs in `results/processed/`;
- the manuscript sources in `manuscript/p*.tex` and `manuscript/results_macros.tex`.

**Scope of this release task.** No experiment, statistical procedure or manuscript text was changed while preparing the release.

**Legend for "Affects":** C = code, I = scientific interpretation, W = manuscript wording, D = documentation.

| ID | Topic | Affects | Status in v4 / release | Author decision |
|---|---|---|---|---|
| D1 | Strategy ordering in the sensitivity grid | I, W, D | Resolved in wording | None |
| D2 | DES vs Eq. (3) circularity | I, W, D | Resolved in wording | None |
| D3 | Holm family for E3 | C, I, W | Implemented (primary 12 / secondary 36) | Already approved; re-confirm |
| D4 | Bootstrap interval type | C, W | BCa implemented | Already approved; re-confirm |
| D5 | COBYLA MAPE denominator | W, D | Both definitions reported | None |
| D6 | Analytical vs DES shot time | W, D | Documented (0.79%) | None |
| D7 | Session semantics, single trace, no inference | I, W, D | Documented as assumptions | None |
| D8 | Meaning of p₂ | W, D | Documented | None |
| D9 | COBYLA unequal checkpoint seeds | C, I, W | Complete-seed rule implemented in E4 | Already approved; re-confirm |
| D10 | COBYLA checkpoint definition | I, W, D | Documented | None |
| D11 | ibm_fez timing provenance | W, D | Documented as a secondary source | Confirm the citation |
| D12 | Coverage of independent verification | D | Counts updated with evidence | None |

---

### D1: strategy ordering in the sensitivity analysis *[audit D1]*
- **Description.** The v1 abstract and highlight said the strategy ordering "held" across the 72-cell grid, which overstated the result. The recomputed counts are:
  - batching faster than individual submission in 72/72 cells (`\NSensCone`);
  - session faster than batching in 36/36 cells with queueing > 0 (`\NSensCtwo`);
  - async + session strictly fastest in 33/72 cells (`\NSensCthree`), fastest or tied in 69/72 (`\NSensCthreeTie`), and within 1% of the fastest in 71/72 (`\NSensCthreeb`);
  - for SPSA, asynchronous submission beat sessions in only 8/12 cases (`\NSensCfour`); the conclusion fails at 1 s latency.
- **Files:** `experiments/exp2_sensitivity_v3.py`, `analysis/analyse_sensitivity_v3.py`, `results/processed/sensitivity_*_v3.csv`, `manuscript/p0_front.tex` (abstract and highlights), `p5_results.tex`, `p6_discussion.tex`.
- **Status:**
  - **Resolved in v4 wording.** The abstract now says batching always helped, sessions always helped when queueing was present, and the best SPSA strategy depended on latency.
  - The audit scripts a03–a05 recompute the counts (`audit/outputs/a0*_macro_crosscheck.csv`).
  - Nothing in this repository describes a strategy as universally fastest.
- **Author decision:** none.

### D2: DES comparison is internal consistency, not empirical validation *[audit D2]*
- **Description.** The DES contains Eq. (3) plus I·N_it·t_load plus noise, which was verified to about 1e-14. The 25.7% mean error of Eq. (3) at t_sub = 10 ms is therefore the share of the *assumed* t_load, and the agreement of Eq. (4) holds by construction. The four kinds of evidence are:
  - **analytic estimates:** Eqs. (3) and (4), closed form;
  - **DES estimates:** stochastic simulation under the same assumed parameters;
  - **internal consistency:** the agreement between the two, which checks the implementations and the size of the omitted term;
  - **independent empirical validation:** comparison with real quantum infrastructure. **This was not performed.**
- **Files:** `src/hqcml/des.py`, `src/hqcml/analytic.py`, `experiments/exp1_validation.py`, `experiments/exp1_ablation.py`, `manuscript/p3_arch.tex` (DES paragraph), `p5_results.tex` §7.1, `audit/outputs/a01_*`, `a02_*`.
- **Status:**
  - **Resolved in v4 wording.** The manuscript calls the comparison "internal consistency under shared assumptions, not validation against real infrastructure".
  - The abstract describes the error as the effect of omitting an assumed term.
  - The repository documentation uses the same distinction (`SCIENTIFIC_ASSUMPTIONS_AND_LIMITATIONS.md` §2.2).
- **Author decision:** none.

### D3: E3 Holm family *[audit D4]*
- **Description.** v1–v3 applied Holm over 48 comparisons (4 quantum × 4 classical × 3 datasets), mixing the primary hypothesis with secondary comparisons.
- **Final procedure in code and manuscript (v4).**
  - **Primary family:** the 12 comparisons against the validation-selected classical model. That model is RBF-SVM on every dataset (`classical_is_val_best`).
  - **Secondary family:** the other 36.
  - Both are computed by `analysis/analyse_exp3.py` into `results/processed/exp3_base_quantum_vs_classical_tests.csv` (columns `family`, `w_p_holm_primary`, `t_p_holm_primary`). The 48-test values remain in `w_p_holm`.
- **Recomputed primary-family Holm p-values (Wilcoxon) for QKM vs RBF-SVM**, read from that file during release preparation:

  | Dataset | Family of 12 | Family of 48 | Mean difference |
  |---|---|---|---|
  | WBCD | 0.0454 | 0.593 | −0.009 |
  | Wine | 0.0421 | 0.337 | −0.015 |
  | Digits | 0.00545 | 0.038 | −0.015 |

  They agree with the brief's values (0.045, 0.042, 0.0055).
- **Mismatches.** The audit script a04 recomputed these values independently from raw data (Holm over 12) with no mismatch. Symmetric tuning keeps its own pre-defined family of 9.
- **Status:** **implemented in v4.** The manuscript calls the kernel gap small and borderline, and it depends on the family.
- **Author decision:** the primary family was approved in the previous round ("yes" to the recommended defaults). The authors should confirm it is their final choice before release.

### D4: bootstrap uncertainty *[audit D6]*
- **Description.** The percentile bootstrap can under-cover at n = 10–20.
- **Investigation result: BCa is implemented.**
  - `src/hqcml/metrics.boot_mean_ci` is a bias-corrected and accelerated bootstrap (Efron 1987) with 100,000 resamples and a jackknife acceleration.
  - The v3 percentile version is kept as `boot_mean_ci_pct`.
  - Processed tables carry the percentile and t-intervals as sensitivity columns.
  - Unit tests: `tests/test_audit_v4.py`.
- **Remaining limitation.** BCa is still approximate at n = 10–20, and intervals for accuracies fall on a lattice. This is documented in the manuscript (Sec. 6) and in `SCIENTIFIC_ASSUMPTIONS_AND_LIMITATIONS.md`.
- **Status:** **implemented and documented.** The change from percentile to BCa is recorded in `audit/reports/v4_before_after_changes.md` and `CHANGELOG.md`.
- **Author decision:** approved previously; re-confirm.

### D5: COBYLA MAPE denominator *[audit D7]*
- **Description.** The reported 10.2% (`\NEoneCobMAPE`) is the mean of abs(counted − nominal)/nominal, with the a-priori (nominal) count as denominator. With the executed count as denominator (standard MAPE), the values are 6.4% (`\NEoneCobMAPEstd`) and a maximum of 44.4% (`\NEoneCobMaxstd`).
- **Implementation:** `analysis/analyse_exp1.py` (nominal denominator) and `analysis/numbers_registry_v4.py` (standard denominator), using `results/raw/exp1_counts.csv`.
- **Status:**
  - **Resolved.** Sec. 7.1 of the manuscript states both definitions and both values.
  - The causes of the deviations (over-runs to P+2, and early stops at the trust-region lower bound) are named.
- **Author decision:** none.

### D6: analytical vs DES shot time *[audit D8, part]*
- **Description.** The analytical t_shot uses measurement setting 0. The DES averages t_shot over the M settings, and settings 1 and 2 add a basis-change gate. The maximum difference is 0.79% (`\NTshotMdiff`).
- **Files:** `src/hqcml/des.py` (`t_shot_from_gates`), `experiments/exp1_validation.py` (columns `t_shot_analytic`, `t_shot_des`), `manuscript/p3_arch.tex`.
- **Status:** **documented** in the manuscript (DES paragraph) and in `SCIENTIFIC_ASSUMPTIONS_AND_LIMITATIONS.md` §2.1.
- **Author decision:** none.

### D7: session semantics *[audit D9]*
- **Description.** The modelling assumptions are:
  - with a session, the queueing delay is paid once per run, and then W workers are free;
  - queueing is exogenous;
  - each workflow is driven by one executed trace (WBCD, seed 0);
  - inference is not simulated;
  - t_load lumps together compilation, binding and transfer.
- **Files:** `src/hqcml/des.py`, `experiments/exp2_systems.py`, `manuscript/p3_arch.tex` ("Modelling assumptions of the DES", items i–v).
- **Status:** **disclosed** in the manuscript and in `SCIENTIFIC_ASSUMPTIONS_AND_LIMITATIONS.md` §2.1.
- **Author decision:** none.

### D8: two-qubit error parameter *[audit D10]*
- **Description.** p₂ is the total probability of a non-identity two-qubit Pauli error. This matches `src/hqcml/simulator.py`, where each of the 15 Paulis has probability p₂/15, and it is unit-tested. For this channel, the average gate infidelity is 4p₂/5.
- **Status:**
  - **Documented.** `manuscript/p4_method.tex` gives the channel, the 4p₂/5 relation and the conversion p₂ ≈ 1.25 × (quoted average gate error).
  - The repository documentation adds that this relationship assumes depolarising errors and is not an equivalence with real device errors.
- **Author decision:** none.

### D9: COBYLA checkpoint handling *[audit D12]*
- **Description.** For L = 1 (P = 8), COBYLA stopped early in every seed. Checkpoint 75 therefore exists for only 3, 5 and 6 of 10 seeds (Digits, WBCD, Wine), and checkpoint 100 for none.
- **v4 rule:** E4 candidate configurations must be present for all 10 seeds.
  - `analysis/exp4_exp5.py` excludes 3 configurations and lists them in `results/processed/exp4_excluded_incomplete_configs_v4.csv`.
  - With and without the rule, no Table 13 selection changes, as the audit had predicted.
- **Status:** **implemented and documented.**
- **Author decision:** approved previously; re-confirm.

### D10: COBYLA checkpoint definition
- **Description.** Checkpoint k is the k-th evaluated (trial) point, not the best point so far, so COBYLA checkpoints include exploratory points.
- **Files:** `src/hqcml/vqc.py` (checkpoint callback), `manuscript/p4_method.tex` (checkpoint records), `p6_discussion.tex`.
- **Status:** **documented** in the manuscript, which notes that this disadvantages COBYLA in matched-budget curves, and in the repository documentation.
- **Author decision:** none.

### D11: hardware timing citation
- **Description.** t_2q = 68 ns is the median CZ gate time of `ibm_fez` on 4 July 2024, as compiled from IBM calibration data in a **secondary source** (AbuGhanem, arXiv:2410.00916; *J. Supercomput.* 81:687, 2025). It was not measured by this project. All other device timings are assumptions.
- **Files:** `configs/device.json` (its `_note` still uses the earlier reference label "r88"; the value is unchanged), `manuscript/p3_arch.tex` (Table 3 and text), `manuscript/revised_references.bib`.
- **Status:** **documented** as a secondary-source value in the manuscript and the repository.
- **Author decision:** confirm the bibliographic entry against the published version before submission.

### D12: independent verification coverage
- **Previous audit (Phase 1, v3 manuscript):** 342 rows; 86 verified, 9 verified with minor discrepancy, 247 pipeline-generated, 0 incorrect.
- **Current state (v4 manuscript, release),** from `audit/traceability/result_traceability_matrix.csv` (built by `audit/scripts/a06_build_traceability_matrix.py`):

  | | Count |
  |---|---|
  | Rows | 359 (350 registered manuscript macros + 9 table-level rows) |
  | Independently verified | 204 |
  | Verified with minor discrepancy | 0 |
  | Pipeline-generated, not independently recomputed | 155 |
  | Not verified / requires investigation | 0 |

  Of the numbers cited in the running text, 161 of 213 are independently verified, including every number in the abstract. Values recomputed by the audits: 196, with 0 discrepancies (`audit/outputs/a03`–`a05_macro_crosscheck.csv`).
- **Why the counts changed:**
  1. The v4 manuscript added macros (for example the standard-MAPE values and the BCa intervals), which added rows.
  2. Audit scripts a04 and a05 extended independent recomputation to further values.
  3. The 9 "minor discrepancies" were wording issues (D3/D5/D6-type: "up to" for a mean, an unstated denominator, unstated counts). The v4 text corrected them, so their values are now verified without qualification.
- **Status:** **documented with evidence.** The release run reproduced `verify_v3.json` and the audit outputs (see `FINAL_GITHUB_READINESS_REPORT.md` §E).
- **Caveat.** The audit scripts were written by the same AI system that wrote the pipeline, though separately from it. This is independent recomputation from raw data, **not an independent human replication.** No document in this repository states that every manuscript number has been independently recomputed.
- **Author decision:** none.

---

## Other open items outside D1–D12
These are carried over from `v4_unresolved_issues.md` and `v4_author_action_items.md`.

*[audit D5]* author declarations:
- CRediT roles;
- repository URL and DOI;
- the AI-use statement;
- compilation with the official Elsevier class (the repository contains a **stub** `elsarticle.cls`).

These remain **open author actions**, and no placeholders have been filled.
