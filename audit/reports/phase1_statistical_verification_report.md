# Statistical verification report (Stage 4, independent)

All recomputations were done in `audit/scripts/a02_independent_recompute.py` with a separate implementation of Holm and the bootstrap, using `scipy.stats.wilcoxon` directly. None of the p-values below were copied from earlier outputs.

| # | Item | Result | Status |
|---|---|---|---|
| 1 | Paired Wilcoxon, E2 key comparison | 24 tests, 23 significant after Holm. Only kernel parallel_session vs parallel is not significant (Holm p = 0.898). Identical to the stored file. | Verified |
| 1 | Paired Wilcoxon, E3 quantum vs classical | 48 tests recomputed. The significant set vs RBF-SVM matches the stored file exactly (10 of 12). | Verified; see family issue (row 3) |
| 1 | Paired Wilcoxon, symmetric tuning | 9 of 9 significant, max Holm p = 0.002 | Verified |
| 2 | Paired t-tests | Recomputed with `scipy.stats.ttest_rel` for the 12 quantum vs RBF-SVM comparisons; maximum difference from stored values 9e-17. E2 uses log times. | Verified |
| 3 | Holm correction | Implementation correct (unit test plus an independent implementation). **Family definitions:** E2 = 24; sensitivity = 252; E3 main = 48, of which only 12 are the comparisons against the validation-selected model; symmetric tuning = 9; E4 = 30; sweeps = 162. The E3 main family mixes primary and secondary hypotheses. With the primary family of 12, QKM vs RBF-SVM is significant on WBCD (0.045) and Wine (0.042) as well as Digits (0.0055). | **Issue D4** |
| 4 | Cohen's d_z | mean(d)/sd(d, ddof=1); matches the stored values (QKM WBCD −0.485, Wine −0.551, Digits −0.909) | Verified |
| 5 | Rank-biserial r | Matched-pairs definition (R⁺ − R⁻)/ΣR over non-zero differences; recomputed for the same 12 comparisons, maximum difference 1e-16 (d_z: 4e-16) | Verified |
| 6 | Bootstrap CIs (accuracy) | Independent percentile bootstrap (different RNG, 20,000 resamples) reproduces all 24 baseline intervals within ±0.0025. The intervals are bounded by construction. **Caveat:** the percentile bootstrap under-covers at n = 10–20. | Verified; issue D6 |
| 7 | Covariance-aware delta method | Formula checked in code: σ²_lnR = gᵀΣg with g = (1, −1, −1, 1) over relative seed means, and Var(ΔlnE) with a −2cov term. Median σ_cov/σ_indep = 0.99 for R_QC and 0.68 for Ψ. Consistent with the measured correlation of consecutive checkpoint errors (median 0.65). | Verified (code review and outputs) |
| 8 | Seed-subsampling sensitivity | Design read (2,000 random subsets; uncorrected Wilcoxon). With 5 seeds a two-sided exact Wilcoxon cannot reach p < 0.05 (minimum p = 0.0625), so 0.00 at k = 5 is structural, not evidence. | Verified; interpretation stated correctly in the manuscript |
| 9 | CIs for modelled times | t-intervals over 20 paired seeds; summary means match to 4.6e-16 | Verified |
| 10 | Bounded accuracy CIs | 0 reported intervals exceed 1. The Wine RBF-SVM (all features) gives t-interval 0.9932–1.0012 and bootstrap 0.9931–1.000. | Verified |
| — | Pairing by seed | E3: every model of a seed shares one split, checked by index alignment in a02. E2/sensitivity: the same DES seed across strategies (seed·7919+17) and aligned seed indices (asserted). R_QC/Ψ: one bootstrap index vector applied to all quantities (code). | Verified |
| — | Exact vs approximate Wilcoxon | SciPy uses the exact distribution only without ties or zeros. Accuracy differences contain many ties and zeros, so most E3 p-values use the normal approximation with zeros dropped (`zero_method='wilcox'`). This is acceptable, but it should be stated. | Minor (state in Methods) |

## Recommendation for Phase 2
1. Define the primary family for RQ3 as the 12 comparisons against the validation-selected model, and report the remaining 36 as secondary.
2. Use BCa intervals, or report the coverage caveat.
3. State the Wilcoxon method: exact or normal approximation, and the zero handling.
