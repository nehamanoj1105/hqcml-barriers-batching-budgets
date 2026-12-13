# FGCS citation candidates (verified; for Phase 3, not yet inserted)

Every entry below was checked against at least one primary or indexing source on 11 December 2026: arXiv journal-reference, publisher page, OSTI/ORNL record, dblp/researchr, or the authors' own repository. Following the master prompt, these are proposed only where they support a specific argument in the paper; they are not added to raise the citation count. The bibliography already contains 3 FGCS papers: Shehata 2026, Buchs 2026 and Markidis 2026. Their metadata corrections are listed at the end.

## A. Recommended additions (FGCS)

| Key | Reference (verified) | Where it supports the paper | Verified by |
|---|---|---|---|
| Nguyen2024QFaaS | H. T. Nguyen, M. Usman, R. Buyya, "QFaaS: A Serverless Function-as-a-Service framework for Quantum computing", *Future Gener. Comput. Syst.* 154 (2024) 281–300, doi:10.1016/j.future.2024.01.018 | Related work, execution infrastructure: serverless execution of hybrid quantum–classical functions. It manages backends and deployment; it does not model optimiser-generated circuit structure. | arXiv:2205.14845 journal-ref; authors' GitHub citation |
| Beck2024 | T. Beck, A. Baroni, R. Bennink, G. Buchs, et al., "Integrating quantum computing resources into scientific HPC ecosystems", *Future Gener. Comput. Syst.* 161 (2024) 11–25, doi:10.1016/j.future.2024.06.058 | Quantum–HPC integration: the QPU as an accelerator in HPC workflows. It motivates the remote shared-accelerator view used in Sec. 1. | ORNL/OSTI record; dblp; INSPIRE |
| Cranganore2024 | S. S. Cranganore, V. De Maio, I. Brandic, E. Deelman, "Paving the way to hybrid quantum–classical scientific workflows", *Future Gener. Comput. Syst.* 158 (2024) 346–366, doi:10.1016/j.future.2024.04.030 | Workflow-level formalisation of hybrid quantum–classical execution. This study adds the per-barrier circuit workload of the optimiser inside one task. | NSF-PAR copy of the published article; ISI record |
| Gou2026 *(optional)* | "Distributed machine learning based on quantum cloud with quantum homomorphic encryption", *Future Gener. Comput. Syst.* 175 (2026) 108053, doi:10.1016/j.future.2025.108053 | Variational QML executed through a quantum cloud: an FGCS example of QML as a cloud workload. **Author list not yet verified**; retrieve it from ScienceDirect before use. | ScienceDirect abstract page |

## B. Recommended non-FGCS addition (closest related DES work)

| Key | Reference | Reason |
|---|---|---|
| Nguyen2024iQuantum | H. T. Nguyen, M. Usman, R. Buyya, "iQuantum: A toolkit for modeling and simulation of quantum computing environments", *Software: Practice and Experience* (2024), doi:10.1002/spe.3331 | A discrete-event (CloudSim-based) simulator for quantum task scheduling in quantum clouds. It is the closest prior DES work. Reviewers are likely to ask how our DES differs: ours is driven by executed per-barrier optimiser traces and models synchronisation barriers inside one training job. **Volume and page numbers still to be retrieved** from Wiley before use. |

## C. Corrections to existing FGCS entries

| Key | Problem | Verified correction |
|---|---|---|
| Markidis2026 | DOI missing | doi:10.1016/j.future.2025.107993; FGCS 174 (2026) 107993; title ends "… methods, algorithms, and systems Vol II" (ACM DL, ScienceDirect special-issue page) |
| Buchs2026 | DOI flagged "not confirmed" in the bib | FGCS 182 (2026) 108487 confirmed (ORNL and researchr records). The DOI string 10.1016/j.future.2026.108487 is **still unconfirmed**: either confirm it on ScienceDirect or cite without the DOI. |
| Shehata2026 | — | FGCS 174, article 107980, doi:10.1016/j.future.2025.107980. Online June 2025; the volume is dated 2026, so the year 2026 is correct for the volume. |
| AbuGhanem2024 (not FGCS) | cited as arXiv | Published: M. AbuGhanem, "IBM quantum computers: evolution, performance, and future directions", *J. Supercomput.* 81 (2025) 687, doi:10.1007/s11227-025-07047-7. Check that the published Table 4 keeps the ibm_fez values. |

## D. Considered and not recommended
- "Quantum integrated HPC: layered architecture" (arXiv:2604.19814): accepted in the FGCS special collection but not yet published with volume and DOI. Cite only once it is published.
- "Quantum machine learning algorithms for anomaly detection: a review", FGCS 166 (2025) 107632: not relevant to the execution-system argument.
- "NetQIR", FGCS 174 (2026) 107989: about distributed quantum computing, not hybrid training workloads.

## BibTeX (verified fields only)
```bibtex
@article{Nguyen2024QFaaS, author={Nguyen, H. T. and Usman, M. and Buyya, R.}, title={{QFaaS}: A Serverless Function-as-a-Service framework for Quantum computing}, journal={Future Gener. Comput. Syst.}, volume={154}, pages={281--300}, year={2024}, doi={10.1016/j.future.2024.01.018}}
@article{Beck2024, author={Beck, T. and Baroni, A. and Bennink, R. and Buchs, G. and others}, title={Integrating quantum computing resources into scientific {HPC} ecosystems}, journal={Future Gener. Comput. Syst.}, volume={161}, pages={11--25}, year={2024}, doi={10.1016/j.future.2024.06.058}}
@article{Cranganore2024, author={Cranganore, S. S. and De Maio, V. and Brandic, I. and Deelman, E.}, title={Paving the way to hybrid quantum--classical scientific workflows}, journal={Future Gener. Comput. Syst.}, volume={158}, pages={346--366}, year={2024}, doi={10.1016/j.future.2024.04.030}}
```
