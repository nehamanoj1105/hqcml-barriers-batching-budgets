# FGCS submission readiness report (v4)

## Verdict: **Ready after minor corrections**

The technical work is complete. Every critical and major issue found in the audit has been corrected and re-verified, and no experiment needed to be rerun. The remaining blocking items are author-specific formalities: repository/DOI, CRediT, confirmation of the declarations, and compilation with the official Elsevier class. None of them changes the science.

The manuscript should **not** be submitted until these items are done. There is also a substantive scientific risk the authors should weigh: systems reviewers are likely to ask for validation against real infrastructure (see section 3).

## 1. Acceptance criteria (master prompt, section 16)
| # | Criterion | Met? | Evidence |
|---|---|---|---|
| 1 | Every reported numerical result is traceable | **Yes** | 350 macros, each with source file and script; 9 tables (`result_traceability_matrix.csv`) |
| 2 | Every critical calculation independently verified | **Yes** | 196 values recomputed with separate code, 0 discrepancies; all abstract numbers; Table 13; all primary tests. 52 secondary in-text numbers are pipeline-generated only (listed). |
| 3 | QKM sampling matches the stated method | **Yes** | Stratified in 420/420 runs |
| 4 | Training/inference accounting consistent | **Yes** | Table 7, Table 12 and Fig. 3 use the same definition; shares recomputed |
| 5 | Matched-budget selection free of test leakage | **Yes** | Code review; unit test; independent re-implementation, 15/15 cells |
| 6 | Statistics reproducible | **Yes** | Wilcoxon, t, Holm (families stated), d_z, r, BCa recomputed |
| 7 | DES assumptions and limitations explicit | **Yes** | Sec. 5.2 assumptions paragraph; Table 4; threats table |
| 8 | Claims supported by verified results | **Yes** | Overstatements D1–D3 corrected; kernel conclusion qualified |
| 9 | Figures and tables match final outputs | **Yes** | Regenerated from v4 outputs; pipeline deterministic |
| 10 | No unintended placeholders | **Yes** | 6 intentional author-action markers only |
| 11 | AI and authorship declarations ready for approval | **Yes** | Drafted; marked for confirmation |
| 12 | Reproducibility package complete | **Yes (not deposited)** | Code, configs, raw and processed data, scripts, README, environment, `run_all_v4.sh` |
| 13 | PDF compiles without unresolved references | **Yes** | 0 undefined, 0 overfull, 45 pp (stub class) |
| 14 | Three independent reviews completed | **Yes** | `quantum_`, `systems_`, `fgcs_reviewer_report.md` |
| 15 | No critical unresolved technical issue | **Yes** | See `technical_audit_report.md`; only author items remain open |

## 2. What changed in v4
- **Corrections:** the abstract and highlights were corrected for the sensitivity, time-model and kernel claims.
- **Statistics:** primary Holm family; BCa intervals; complete-seed matched-budget pool. The approved defaults changed no selection; they changed the kernel significance wording.
- **Reframing:** the closed-form-model vs DES comparison is now presented as a consistency analysis.
- **Transparency:** DES assumptions, the noise convention, COBYLA mechanisms and the Fez source wording are now stated.
- **Positioning:** the framework framing has three contributions tied to experiments. Verified FGCS references were added (QFaaS, Beck 2024, Cranganore 2024), plus iQuantum, and metadata were fixed.
- **Discussion and conclusion:** systems implications and mechanism explanations were strengthened; the conclusion and future work were rewritten.
- **Verification:** 11 new unit tests (55 in total) and the independent audit package.

Details are in `modification_tracking_sheet.csv` and `before_after_changes.md`.

## 3. Risk assessment for peer review
| Risk | Likelihood | Mitigation available now | Mitigation requiring new work |
|---|---|---|---|
| "No real-system validation" (systems reviewers) | **High** | Disclosed throughout; positioned as a characterisation under assumptions; sensitivity grid | One measured trace from a cloud QPU or a runtime with a simulator backend |
| "Small-scale quantum evidence" (QML reviewers) | Medium | Disclosed; FGCS scope is systems-first | Gate-noise width sweep |
| "No scheduler evaluated" | Medium | Implications stated as guidance, not as a result | Rule-based policy experiment |
| Length | Medium | — | Move Tables 2, 3, 5, 6 and Figs. 10–11 to supplementary material |

**Expected outcome if submitted after the author items:** sent to review. Major revision is the most likely first decision, driven by the real-system validation question. Minor revision is possible if the editor accepts a simulation-based characterisation.

## 4. Files in `final_fgcs_revision/`
| Deliverable | Files |
|---|---|
| A. Revised manuscript | `revised_manuscript.tex`, `revised_manuscript.pdf`, `revised_references.bib`, `figures/`, `tables/` (sources in `manuscript_build/`) |
| B. Technical audit | `technical_audit_report.md`, `project_inventory.md`, `result_traceability_matrix.csv`, `result_traceability_report.md`, `experiment_verification_report.md`, `statistical_verification_report.md`, plus `audit/` (Phase 1 reports, scripts, outputs) |
| C. Modification documentation | `modification_tracking_sheet.xlsx`/`.csv`, `before_after_changes.md`, `figure_table_inventory.md`, `unresolved_issues.md` |
| D. Reviewer reports | `quantum_reviewer_report.md`, `systems_reviewer_report.md`, `fgcs_reviewer_report.md` |
| E. Submission readiness | this file, `data_availability_readme.md`, `author_action_items.md`, `fgcs_citation_candidates.md` |
| F. Reproducibility package | `experiment_code/` (scripts, configs, raw and processed outputs, figures, tests, `run_all_v4.sh`, `environment.txt`), `audit/`, `manuscript_build/` |
| Backup | `backup/v3_snapshot_*.tar.gz` (audited v3 state, SHA-256 listed) |
