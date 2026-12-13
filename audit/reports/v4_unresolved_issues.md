# Unresolved issues (v4)

## A. Blocking for submission (author action; see `author_action_items.md`)
| # | Issue | Why it cannot be resolved here |
|---|---|---|
| U1 | No public repository or archived DOI exists. The data-availability statement says "will be deposited". | Requires the authors' GitHub/Zenodo accounts and their decision to publish. Nothing has been deposited, and no DOI is invented. |
| U2 | CRediT roles are not assigned; the table shows "?". | Contributions cannot be verified from the project files. |
| U3 | The AI-use statements (Methods 6.8 and the declaration) need the authors' confirmation of human review. | Only the authors can confirm. |
| U4 | Funding and competing-interest statements, and the affiliations, need confirmation. | Author-specific information. |
| U5 | The manuscript must be compiled with the official Elsevier `elsarticle` class. The preview uses a stub class. | The official class is not in this environment. |

## B. Scientific limitations (disclosed in the paper; not fixable without new resources)
| # | Issue | Impact | What would resolve it |
|---|---|---|---|
| S1 | **No validation against real quantum infrastructure.** All execution times are modelled under assumed parameters. | Main expected reviewer objection (Reviewer B: likely major revision) | A small measured trace: per-job latency, queueing and per-circuit overhead from a cloud QPU, or a provider runtime with a simulator backend, used to calibrate one grid cell |
| S2 | Four-qubit noisy simulation; the width sweep uses readout noise only; simplified noise model | Limits the QML conclusions | Gate-noise runs at n = 6–8 (hours to days on 2 cores) |
| S3 | Small binary datasets; Digits substituted for Fashion-MNIST | External validity | Larger datasets |
| S4 | No scheduling-policy experiment or multi-tenant contention | Systems contribution remains a characterisation | Rule-based policy using the barrier structure; multi-job DES |
| S5 | The re-execution audit was sample-based for VQC, DES and classical cases. The independent recomputation audit was AI-assisted. | Independence of verification | Human re-run of `run_all_v4.sh --rerun-experiments` and review of the audit scripts |

## C. Minor (optional before submission)
| # | Issue |
|---|---|
| M1 | 52 numbers cited in the text are pipeline-generated but not independently recomputed (listed in `result_traceability_report.md`). None appears in the abstract. |
| M2 | iQuantum (SPE 2024): volume and page numbers still to be added from the publisher record. Optional Gou 2026 (FGCS) not added because its author list was not verified. |
| M3 | Kernel Gram-matrix eigenvalues (non-PSD under shot noise) not reported (Reviewer A5). |
| M4 | No incumbent-based sensitivity analysis for COBYLA checkpoints (D13). |
| M5 | Figure notes print at about 5–6 pt; grayscale readability is limited in Figs. 9–12. |
| M6 | Stale equation numbers in test and figure file names (`*eq11*`); no content effect. |
| M7 | Length: 45 preprint pages with 16 tables and 14 figures. Consider moving Tables 2, 3, 5, 6 and Figs. 10–11 to supplementary material. Check the current FGCS Guide for Authors for limits. |
