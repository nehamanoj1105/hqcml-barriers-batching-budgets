# Reviewer C: FGCS journal reviewer (internal, adversarial review of v4)

## Summary
The paper proposes a workload-to-execution-to-resource-evaluation framework for HQCML training. It derives optimiser-specific circuit workloads and checks them against instrumented runs. It drives a discrete-event model of the execution pipeline with executed traces and studies batching, queueing, sessions and parallel workers under assumed parameters. Finally it evaluates simulated VQCs and a quantum kernel against classical baselines with training, validation and inference accounting, matched budgets and two resource-normalised indicators. No QPU is used and no advantage is claimed.

## 1. Major concerns
1. **Novelty versus evidence.** The link between optimiser barrier structure and execution mechanisms is a genuine and useful framing for FGCS. Its quantitative support, however, comes entirely from simulation under assumed timings. The novelty argument rests on the *characterisation*, not on a new system. The paper now says so explicitly ("does not propose a new scheduler or a new quantum algorithm"), and this is the right positioning.
2. **Experimental completeness for a systems venue.** There is no measured trace, no multi-tenant scenario and no evaluated policy. Reviewers may consider the study incomplete for FGCS's systems readership (see Reviewer B, B5 and B6).
3. **Length and density.** The manuscript runs to 45 preprint pages with 16 tables and 14 figures. Several tables (2, 3, 5, 6) and Figs. 10–11 could move to supplementary material. Check the current Guide for Authors before submission.

## 2. Minor concerns
1. The abstract is 249 words. Confirm the journal's current abstract limit.
2. Five highlights, each within 85 characters: compliant.
3. The related-work table now includes QFaaS and iQuantum. Make sure the "difference" column stays factual; it currently does.
4. iQuantum's volume and page numbers are still missing from the bibliography; complete them from the publisher.
5. Floats are now placed near the text, and the threats table breaks across pages correctly.

## 3. Required corrections (status in v4)
| # | Correction | Status |
|---|---|---|
| C1 | Frame the contribution as a framework with three connected parts, each tied to an experiment | **Done** (Introduction) |
| C2 | Strengthen the FGCS positioning with verified references | **Done**: QFaaS, Beck et al., Cranganore et al. (FGCS) and iQuantum (SPE) added; metadata of existing FGCS entries corrected |
| C3 | Accurate abstract and limitations | **Done**: no-QPU, no-advantage, sensitivity statement corrected; limitations list complete |
| C4 | Traceability and reproducibility | **Done**: every number is a macro with a source. The audit recomputed 196 registered values, including every number in the abstract, with 0 value discrepancies. 55 unit tests. |
| C5 | Declarations ready for author approval | **Ready, but not complete**: CRediT table, AI declaration, competing interests, funding and data availability all carry author-action markers |
| C6 | Shorten or move material to supplementary files | **Not done**: authors' decision |

## 4. Questions likely in peer review
- What would change if the study were repeated on one real cloud QPU?
- Is the framework reusable? That is, can another optimiser be plugged in by supplying its barrier structure?
- How does this work relate to the FGCS literature on scheduling of accelerators and workflows beyond quantum computing?
- Are the resource-normalised indicators proposed here or taken from the literature? (They are defined in the paper and shown to be uninformative. Is that a contribution or a negative result? The paper treats it as a negative result.)

## 5. Assessment and publication readiness
- **Rigour, reproducibility, limitations, discussion:** good after v4.
- **Novelty and relevance:** adequate for FGCS as a characterisation study.
- **Main risk:** reviewers asking for real-system validation.
- **Formal readiness:** blocked only by author items (repository/DOI, CRediT, confirmation of the declarations, compilation with the official Elsevier class).

**Overall verdict from this reviewer:** ready after minor corrections of a formal kind (author items), with a substantive risk of a major-revision request on real-system validation.
