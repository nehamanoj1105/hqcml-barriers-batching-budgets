# Figure and table inventory (v4)

**Provenance codes:**
- A: analytical
- I: instrumented
- S: simulated circuits
- M: DES-modelled under assumed parameters
- H: host-measured

All data figures are vector PDFs from `experiment_code/experiments/make_figures_v3.py`, each with a `.source.txt` listing the data files read. Data tables come from `make_tables_v3.py` and `make_table_sens_v3.py`. Text values come from `results_macros.tex`.

**Checks applied to every item:**
- equation references against the compiled numbering: Eq. (1) counts, (3) batched time, (4) extended time;
- axis labels and units;
- legends;
- interval type stated in the caption;
- provenance stated;
- values against source data, by audit recomputation for the starred items.

**Regeneration policy.** Figures were regenerated only where labels or data presentation changed (BCa intervals; v3 label fixes). Technically correct figures were not redrawn for aesthetics.

## Figures
| No. | Label | Content | Provenance | Equation refs | Interval | v4 status |
|---|---|---|---|---|---|---|
| 1 | fig:axes | Design axes → workload properties (TikZ) | conceptual | – | – | unchanged |
| 2 | fig:arch | Execution pipeline and evidence kinds (TikZ) | conceptual | – | – | unchanged |
| 3 | fig:counts | A-priori Eq. (1) vs instrumented training circuits; COBYLA count error | A vs I | Eq. (1) ✓ | – | unchanged (v3 label fix) ★ |
| 4 | fig:eq11 | Eq. (3) vs mean DES time | A vs M | Eq. (3) ✓ | – | unchanged ★ |
| 5 | fig:ablation | MAPE of Eq. (3) by t_sub, DES effects removed one at a time | A vs M | Eq. (3) ✓ | – | unchanged ★ |
| 6 | fig:batch | Batching speed-up vs b, five latencies | M | – | – | unchanged ★ |
| 7 | fig:workers | Worker speed-up | M | – | – | unchanged ★ |
| 8 | fig:strategies | Five strategies × three workloads | M | – | t-interval | unchanged ★ |
| 9 | fig:qc | Quantum vs classical accuracy (pilot-tuned VQCs) | S, H | – | **BCa** | regenerated; stale Fashion-MNIST note removed from caption ★ |
| 10 | fig:noise | p₂ and r sweeps | S | – | **BCa** | regenerated |
| 11 | fig:sweeps | Shots, depth and width sweeps | S | – | **BCa** | regenerated |
| 12 | fig:matched | Matched-budget curves (complete-seed candidates) | S, I | Eq. (6) ✓ | **BCa** | regenerated; selections unchanged ★ |
| 13 | fig:rqc | R_QC vs cost ratio; spread by cost definition | S, I, M, H | Eq. (7) ✓ | – | unchanged ★ |
| 14 | fig:psi | Ψ_R with paired bootstrap intervals; resolved / CI-only / neither | S, I | Eq. (8) ✓ | paired bootstrap | unchanged ★ |

★ = values in the figure's data source recomputed by the audit.

**Fonts and colour.**
- Legend text is 7 pt and the in-figure provenance notes are 6.5 pt at native size. Figures are scaled to the text width, so the notes print at roughly 5–6 pt; they are readable but small.
- Series are distinguished mainly by colour. Markers are used in some panels, so grayscale readability is limited in Figs. 9–12.

Both are listed as minor items in `unresolved_issues.md`, with a recommendation to enlarge the notes and add line styles for print.

## Tables
| No. | Label | Content | Generated | v4 status |
|---|---|---|---|---|
| 1 | tab:related | Positioning against closest studies | manual (verified refs) | **QFaaS and iQuantum rows added** |
| 2 | tab:axes | Design axes → workload | manual | unchanged |
| 3 | tab:notation | Notation | manual | unchanged |
| 4 | tab:params | Assumed execution parameters | manual | **Fez provenance wording; t_load scope and sensitivity range** |
| 5 | tab:traces | Executed workload traces | generated | unchanged |
| 6 | tab:evidence | Experimental programme | manual | column width fixed |
| 7 | tab:counts | Counts: training, inference, E1 combined | generated | unchanged ★ |
| 8 | tab:timeerr | Time-model MAPE | generated | **caption: a-posteriori counts; consistency analysis** ★ |
| 9 | tab:deskey | Key strategy comparison | generated | unchanged ★ |
| 10 | tab:sens | Sensitivity conclusions C1–C5; Eq. (3)/(4) errors | generated | unchanged ★ |
| 11 | tab:qc | Accuracy, symmetric tuning, classical | generated | **BCa; asterisks from primary family (kernel now marked on all datasets)** ★ |
| 12 | tab:accounting | Training, validation and test circuits; inference share | generated | unchanged ★ |
| 13 | tab:matched | Matched-budget selections | generated | unchanged (complete-seed rule changed nothing) ★ |
| 14 | tab:rqc | log10 R_QC by cost definition | generated | unchanged (partly ★) |
| 15 | tab:psi | Ψ_R by path | generated | unchanged ★ |
| 16 | tab:threats | Threats to validity | manual | **5 rows added; breakable across pages** |

## Document checks (final build)
- **References:** 0 undefined references or citations; no duplicate labels; BibTeX 0 warnings.
- **Layout:** 0 overfull boxes; 45 pages.
- **Floats:** placed near their first reference (`[!tbp]`).
- **Author markers:** 6 author-action markers, each intentional.
