# Result traceability report (Stage 2)

The matrix is in `result_traceability_matrix.csv`: 342 rows, covering the 333 registered number macros and 9 data tables. Columns:

| Column | Content |
|---|---|
| `id` | macro or table |
| `manuscript_location` | section, and whether the number appears in the text |
| `reported_value` | value as reported |
| `source_output` | source output file |
| `source_code` | script that produces it |
| `calculation` | how the value is computed |
| `experiment` | E1–E5 |
| `seeds` | number of seeds |
| `statistical_procedure` | test or interval used |
| `verification_status` | status category |
| `verification_evidence` | how the status was established |

## Status summary

| Status | All registered macros (333) + tables (9) | Macros cited in the text (202) |
|---|---|---|
| Verified (independent recomputation matches) | 86 (incl. 6 tables) | 49 |
| Verified with minor discrepancy (value right; label, definition or interpretation wrong) | 9 (incl. 2 tables) | 7 |
| Not independently verified (produced by the reproducible v3 pipeline; not separately recomputed) | 247 (incl. 1 table) | 146 |
| Incorrect | 0 | 0 |
| Requires rerun | 0 | 0 |

## Coverage of the required quantities

| Quantity | Covered | Status |
|---|---|---|
| Circuit and shot counts; iterations; barriers; circuits per barrier | yes | Verified |
| Execution time; MAPE | yes | Verified with minor discrepancy (D3, D7, D8) |
| Queueing delay, batching, worker and session speed-ups | yes | Verified (9 macros: batching, workers). Session and overhead-share macros not separately recomputed. |
| Classification accuracy; CIs | yes | Verified (24 means and CIs, 12 classical means) |
| Statistical tests, Holm p-values, effect sizes | yes | Verified. Family issue D4. |
| Matched-budget performance | yes | Verified (15/15 Table 13 cells) |
| R_QC | yes | Verified (cells, correlation, range, variance). Ranking Kendall-τ macros not recomputed. |
| Scaling elasticity | yes | Verified (pairs, undefined, resolved, values) |

## Minor discrepancies (value correct)
- `\NEoneMAPETen` (25.7): this is a mean; the abstract says "up to". The largest single run is 45.4%.
- `\NExtAMax` (4.5): a mean; the largest single run is 18%.
- `\NEoneCobMAPE` (10.2): the denominator is the a-priori count, which is non-standard; the standard definition gives 6.4%.
- `\NSensCthree` (33/72): strictly fastest. Including exact ties the count is 69/72; the definition must be stated.
- `\NSensCfour` (8/12): correct, but the abstract's "ordering held" contradicts it.
- `\NQKMpW`, `\NQKMpWi`: correct for a Holm family of 48; the conclusion changes with the primary family of 12.
- Tables 8 and 11: caption definitions (a-posteriori counts; family-dependent asterisks).

## Unverified numbers
The 146 numbers cited in the text that were not independently recomputed are mostly:
- sweep effects (noise, depth, width);
- overhead shares;
- matched-budget test statistics;
- R_QC ranking statistics;
- seed-subsampling fractions;
- model-extension errors;
- symmetric-tuning gain statistics.

Each is produced deterministically by `numbers_registry_v3.py` from a named output, and the pipeline was re-run end to end in v3. If you want every in-text number independently recomputed before submission, Phase 2 can extend `a03_macro_crosscheck.py` to cover them. This is about 2–3 hours of work and needs no new experiments.
