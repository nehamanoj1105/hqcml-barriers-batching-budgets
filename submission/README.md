# submission/: manuscript package as prepared for submission (2026-12-13)

> N. Manoj, T. A, *Barriers, batching and budgets: workload-aware execution and evaluation of hybrid
> quantum–classical machine learning.* Prepared for *Future Generation Computer Systems*; not yet accepted.

| Path | Content |
|---|---|
| `1_Manuscript/Manuscript.pdf`, `1_Manuscript/source/` | Main text (30 pages); `main.tex`, `refs.bib`, `main.bbl`, figures |
| `2_Supplementary_material/` | Supplementary material (9 pages) and its sources |
| `3_Highlights.txt` | Highlights |

**Note:** the repository URL in the Data availability section of `main.tex` was updated to
<https://github.com/nehamanoj1105/hqcml-barriers-batching-budgets> after `Manuscript.pdf` was built. Recompile `main.tex` with the official `elsarticle` class to
refresh the PDF.

This is a rewrite of the earlier manuscript kept in `../manuscript/`, which the analysis pipeline still writes to
(`results_macros.tex`). Unlike that version, `main.tex` contains the numbers as plain text, not as generated
macros. During release preparation every number in `main.tex` and the supplementary sources was checked against
`manuscript/results_macros.tex`, the generated tables, and the raw data. Every reported result matched; the only
numbers not found in the generated outputs were checked separately (training-split sizes 341, 106 and 213, the
44 tests in `tests/test_core.py`, and figures quoted from cited papers).
