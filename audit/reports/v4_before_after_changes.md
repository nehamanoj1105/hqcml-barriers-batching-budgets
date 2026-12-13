# Before / after changes: v3 (audited) → v4 (this revision)

**Integrity of the inputs.** No experiment was rerun and no raw output was changed:
- The `raw_v1_original` and `raw_v2_frozen` checksums verify.
- The v3 raw files match `SHA256SUMS_raw_v3.txt`.
- The derived `exp3_quantum_v3.jsonl` is rebuilt byte-identically.

All v4 changes are re-analyses of existing data, rewording, or additions.

## 1. Changed conclusions or numbers

| Item | v3 | v4 | Why |
|---|---|---|---|
| Kernel vs RBF-SVM, Holm-adjusted p (WBCD / Wine / Digits) | 0.593 / 0.337 / 0.038 (family of 48) | **0.045 / 0.042 / 0.005** (primary family of 12); the 48-test values are reported as secondary | Holm family fixed by RQ3 |
| Kernel conclusion | "not significantly different on two of three tasks" | "significantly but only slightly less accurate; borderline on WBCD and Wine; unstable under seed subsampling" | Same |
| Table 11 asterisks on the kernel row | Digits only | all three datasets | Same |
| VQC vs RBF-SVM, max Holm p | 0.004 (family of 48) | 0.004 (primary family) | unchanged |
| Accuracy intervals | percentile bootstrap, 10,000 resamples | BCa bootstrap, 100,000 resamples. Largest endpoint change: 0.11 (COBYLA, a skewed sweep condition); median 0.003, and 83% of endpoints changed by ≤ 0.01. Means unchanged. | Coverage at n = 10–20 |
| Wine RBF-SVM (all features) interval | 0.993–1.000 | 0.992–1.000 | BCa |
| E4 candidate pool | included COBYLA L1 it75 (3–6 seeds) | excluded (3 configurations) | Complete-seed rule; **all Table 13 selections and values unchanged** |
| Abstract, closed-form model | "underestimated modelled time by up to 25.7%" | "omitting an assumed per-circuit load time … produced a mean error of 25.7% (single runs up to 45.4%)" | Value was a mean; the comparison is circular |
| Abstract, sensitivity | "the strategy ordering held across a 72-cell sensitivity grid" | "batching always helped and sessions always helped when queueing was present, but the best submission strategy for SPSA depended on latency" | C4 held in 8 of 12 cells |
| Sensitivity, async+session | "fastest or within 1% in 71/72; strictly 33/72" | adds "fastest or tied in 69/72" and "not universally the fastest" | Definition made explicit |
| COBYLA count error | "MAPE 10.2%, maximum 80%" | relative to budget 10.2% / 80%; relative to executed count 6.4% / 44.4%; early-stop mechanism named | Denominator stated |
| Highlights | 5 (two overstated) | 5, rewritten, each ≤ 77 characters | D1, D3 |

## 2. Unchanged results confirmed by the independent audit (selection)
- **Counts:** PS 432/432 and SPSA 432/432 exact; COBYLA 351/432 a priori and 432/432 a posteriori; kernel formulas exact in 420/420 runs.
- **E2 key comparison:** 23 of 24 contrasts significant.
- **Strategy spread:** up to 2,921× across strategies (kernel).
- **Inference share:** QKM 79.3 / 57.8 / 70.8%; VQC 0.3–6.7%.
- **Symmetric tuning:** 9 of 9 comparisons significant; no gain over pilot tuning is significant.
- **Table 13:** 15 of 15 cells.
- **R_QC:** corr(ln R, ln cost ratio) = −0.99986.
- **Ψ_R:** 28 of 93 pairs resolved.

## 3. Additions
- **New subsection:** "Modelling assumptions of the DES".
- **Sections rewritten:**
  - Sec. 8.2 (systems implications).
  - The mechanism explanations in Sec. 8.1.
  - The conclusion, with the future-work list.
- **New references:** QFaaS, Beck 2024 and Cranganore 2024 (FGCS); iQuantum (SPE); Efron 1987.
- **Corrected references:** AbuGhanem (now cites the published version), Markidis (DOI added), Buchs (unconfirmed DOI removed).
- **Tests and audit:** 11 unit tests (55 in total); audit scripts a01–a06; 196 registered values recomputed independently with 0 discrepancies.
- **Declarations:** CRediT table for completion by the authors; AI declaration updated to describe Claude's actual involvement.
