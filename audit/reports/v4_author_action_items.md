# Author action items (Neha Manoj, Thushara A)

The PDF marks every item below in red as **AUTHOR ACTION REQUIRED** (6 markers). Delete each `\avr{...}` in the `.tex` once it is resolved.

| # | Action | Where | Notes |
|---|---|---|---|
| 1 | Create a public repository from `experiment_code/` (plus `audit/`), make a GitHub release, and archive it on Zenodo to obtain a DOI | Data availability (Sec. after Funding) | Then change "will be deposited" to "are available" and insert the URL and DOI. Raw outputs are 37 MB, which fits a Zenodo record. Use `data_availability_readme.md` as the repository README. |
| 2 | Complete the CRediT table: replace each "?" with ✓ or blank | CRediT statement | Do not list the AI system. Software, Investigation and Validation were carried out with AI assistance under your direction; credit whoever directed and reviewed that work. |
| 3 | Read and confirm (or edit) the AI statements | Methods 6.8; generative-AI declaration | Elsevier's policy requires AI use in research to be described in Methods and a separate declaration for manuscript preparation. Both are drafted to describe Claude's actual role: code, experiments, figures and tables, audit, reference verification, drafting and editing. |
| 4 | Confirm the competing-interest statement and the affiliations | Competing interests | Check that all affiliations, including any industrial or research-lab affiliation, are listed as you judge appropriate. |
| 5 | Confirm the funding statement | Funding | Currently "no specific grant". |
| 6 | Compile with the official `elsarticle` class (Overleaf "Elsevier" template or CTAN) | whole manuscript | Replace the stub `elsarticle.cls` and `elsarticle-num.bst`, recompile, and check the layout, reference style and page count. |
| 7 | Check the current FGCS Guide for Authors (abstract length, highlights, page and figure limits, cover-letter items) | front matter | Abstract is 249 words; 5 highlights of 72–77 characters. |
| 8 | Optional: add iQuantum's volume and pages from Wiley (doi:10.1002/spe.3331) | bib | — |
| 9 | Optional but recommended: obtain one small measured execution trace (see `unresolved_issues.md`, S1) | Sec. 7.2 / limitations | This is the most effective way to pre-empt the main systems-reviewer objection. |
| 10 | Read the whole manuscript once as authors, especially Table 1 (positioning) against the cited papers | — | All references were verified, but the characterisations in the "difference" column are interpretive. |
