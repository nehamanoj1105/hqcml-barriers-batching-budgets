# Phase 1 technical audit and discrepancy report

**Scope:** manuscript v3 (41 pp.) together with the code, raw data and outputs listed in `project_inventory.md`. This phase was an audit only. The manuscript, scripts and raw data were left untouched, and a backup of the audited state is in `backup/`.

**Audit evidence:** three audit scripts in `audit/scripts/`:
- `a01_simulator_reference_check.py` checks the simulator against a reference built with `np.kron` full unitaries.
- `a02_independent_recompute.py` recomputes the headline results from raw files. It is written from scratch and does not import the project's analysis or metrics code.
- `a03_macro_crosscheck.py` compares 84 manuscript macros with independently recomputed values.

Their outputs are `a01_*.json`, `a02_results.json` and `a03_macro_crosscheck.csv`.

**Overall result:** no implementation error was found that requires rerunning an experiment. All independently recomputed numbers match the manuscript: 84 of 84 macros, all 15 Table 13 cells and all 24 E2 tests. The problems found concern **interpretation, wording and statistical design**. Several of them affect the abstract and must be fixed before submission.

---

## 1. Verification results by audit item

### 6.1 Analytical resource model
- **Parameter shift.** The code evaluates 2P + 1 circuits per data point: one unshifted forward pass plus ±π/2 shifts. Per barrier this gives B·M·(2P+1), so 528 circuits at P = 16 and B = 16. Counts are exact in 432 of 432 runs.
- **SPSA.** The code evaluates 2B circuits per barrier. Counts are exact in 432 of 432 runs.
- **Quantum kernel.** Training uses N(N−1)/2 circuits, validation N·N_val and test N·N_test. All three formulas are exact in 420 of 420 runs.
- **Shots.** Shots equal S × circuits in every VQC run. For the 16 E1 kernel runs, `shots_counted` was **not recorded** (NaN), so for the kernel this equality holds only by construction. *Minor.*
- **COBYLA discrepancy.** Reproduced exactly: 351 of 432 runs match the nominal budget, every run matches the executed evaluation count, MAPE is 10.24% and the maximum error is 80%. I identified two mechanisms by probing SciPy 1.18.1 directly:
  1. **Over-run (72 runs: I = 10, P = 12 and 16).** SciPy's PRIMA-based COBYLA raises `maxfun` to P + 2. It emits the warning "Invalid MAXFUN; it should be at least num_vars + 2; it is set to 14/18". The manuscript describes this correctly.
  2. **Early stop (9 runs: I = 50, P = 4, as few as 37 evaluations).** The trust-region radius reaches its lower bound (SciPy message "trust region radius reaches its lower bound"). The manuscript says only "stopped early" and should name the cause.
- **MAPE definition (D7).** The 10.2% value uses the **a-priori count as the denominator**. Standard MAPE divides by the observed value, which gives 6.4% and a maximum of 44.4%. The manuscript does not state which denominator it uses.
- **Barrier trace (D8).** The executed per-barrier trace equals the analytical N_it for PS and SPSA.
  - The DES time per shot is the **mean over the M measurement settings**: settings 1 and 2 add one basis-change gate.
  - The analytical t_shot uses setting 0 only.
  - The two differ by up to 0.79%. This undocumented difference is a small extra contributor to the Eq. (3) vs DES gap. *Minor.*

### 6.2 QKM sampling: verified correct
- The training subsample is `train_test_split(train_size=N, stratify=y, random_state=seed)`.
- All 420 rows are tagged `stratified_v2`, and the largest class-fraction deviation is 0.0034.
- History: v1 used `rng.permutation(len(Xtr))[:N]`, which is simple random sampling. This was corrected in v2 by rerunning all QKM tasks; both outputs are preserved.
- Wine has only 106 training points, so its kernel uses all of them (N = 106).

### 6.3 Training and inference accounting: verified
Recomputed independently from raw counts and split sizes:

| Dataset | QKM inference share | VQC inference share (PS / SPSA / COBYLA) |
|---|---|---|
| WBCD | 79.3% | 0.9 / 6.7 / 6.7% |
| Wine | 57.8% | 0.3 / 2.2 / 2.2% |
| Digits | 70.8% | 0.5 / 4.3 / 4.3% |

These match the manuscript's "58–79%" and "at most 6.7%". Table 7, Table 12 and Fig. 3 now use the same training-circuit definition. VQC validation and test counts are derived from the evaluation code path, one circuit per sample, not instrumented. The manuscript states this.

### 6.4 DES
- **Event semantics** (read line by line in `des.py`):
  - Blocking mode submits the next job only after the previous one returns.
  - Asynchronous mode submits all jobs of a barrier at once.
  - The FIFO device queue has W identical workers.
  - An exponential background delay is drawn per job, or once per run when a session is used.
  - Job execution time is n_c(S·t_shot + t_load).
  - Lognormal latency is split half uplink, half downlink.
  - The barrier waits for all jobs to finish, followed by Gaussian classical time.
  - All of these match Sec. 5.
- **Independence.** The DES does not call Eqs. (2)–(5).
- **Circularity (D2, Major).** With jitter off and t_load = 0, the DES equals Eq. (3) to a relative error of 7.9e-14. With t_load switched on, the DES exceeds Eq. (3) by exactly I·N_it·t_load (relative error 2.1e-14). The ablation shows that removing t_load cuts the error from 20.9% to 0.46% at 10 ms. **The reported "error of Eq. (3)" is therefore, by construction, the share of the *assumed* 0.5 ms load time in total time, plus jitter noise.** It is not an empirical property of the model. Likewise, the extended Eq. (4), which adds the same term, *must* agree with the DES. Its agreement verifies internal consistency, not validity. Sec. 5 already calls the deterministic test a correctness check, but Sec. 7.1, the abstract and the highlights present the 25.7% figure as a finding about the model.
- **Session semantics (D9, Moderate).**
  - In `parallel_session` a single queueing delay is paid once and then W workers are used freely. This is an idealisation that does not correspond to any documented single-backend provider mode.
  - DES workload traces come from one executed run per workflow, so variability between traces is not modelled.
  - Inference is not included in the DES.
  - None of these three points is stated.
- **Key comparison.** Recomputed: 24 paired Wilcoxon tests, 23 significant after Holm, the exception being kernel parallel_session vs parallel (p = 0.898). Strategy means match to 4.6e-16.
- **Sensitivity grid.** Recomputed:
  - C1 holds in 72/72 cells and C2 in 36/36.
  - **C3, async+session strictly fastest: 33/72. Fastest or tied: 69/72. Within 1%: 71/72.**
  - **C4, SPSA async without a session slower than a session: 8/12.** It fails in all 4 cells at 1 s latency.
  - Worker order holds in 12/12.
  - All numbers match the manuscript, and the SPSA exception is reported in Sec. 7.2. **But the abstract ("the strategy ordering held across a 72-cell sensitivity grid") and the highlight ("strategy conclusions survive a sensitivity grid") overstate the result (D1).**

### 6.5 E3 pipeline and simulator
- **Data.** Splits are stratified 60/20/20 per seed. Scaler, PCA and min-max scaling are fitted on the training split only, and validation/test values are clipped to [0, π]. Classical selection takes the argmax of validation accuracy in 100% of groups. No test data are used for selection anywhere, including E4 and symmetric tuning.
- **Simulator** (a01, independent full-unitary reference): 36 VQC cases covering n = 2–4, L = 1–3, noise-free, readout-only, depolarising-only and combined noise. Maximum absolute expectation error 8.9e-16.
  - Kernel fidelity |⟨ψ(x′)|ψ(x)⟩|² has error 4.4e-16, and the diagonal equals 1.
  - The density matrix after a depolarising step has trace 1, Hermitian error 6e-17 and minimum eigenvalue −1e-16.
  - The shot sampler is unbiased, and its variance (1.772e-3) matches (1−e²)/S (1.777e-3).
  - **Verified correct.**
- **Noise convention (D10, Minor).** p₂ is the total probability of a non-identity two-qubit Pauli error. The reference value 2.848×10⁻³ is IBM's median CZ *error* (an average gate error); for two qubits, average infidelity = 0.8·p. The convention needs to be stated.
- **Final vs checkpoint records.** 1,410 VQC final records share an iteration count with a checkpoint record. Both have identical circuit counts, but their test accuracies are identical in only 35% of cases. They are **independent re-evaluations with fresh shot noise, not duplicate rows**, and E4/E5 correctly use checkpoint records only. No row needs removing.
- **Unit tests (D11, Moderate).** The 44 parametrised tests cover the gates, state-vector/density-matrix equivalence, depolarising channel, readout, shots, the parameter-shift gradient, the kernel, counts, DES semantics, Holm, Ψ and R_QC. They do **not** cover:
  - SPSA and COBYLA counting, including the COBYLA over-run;
  - noisy-kernel correctness;
  - leakage-free preprocessing;
  - matched-budget selection;
  - bounded bootstrap intervals;
  - the covariance-aware σ formulas;
  - the DES t_load term;
  - session semantics with W > 1.

### 6.6 Symmetric tuning: verified
- Each quantum optimiser has 4 candidates, and so does the RBF-SVM it is compared against. Selection is per seed on validation, and no test data are used.
- Means match (a03).
- 9 of 9 comparisons are significant with Holm over 9 (maximum adjusted p = 0.002).
- The gain over pilot tuning is not significant in any case. The manuscript does not overstate this.

### 6.7 E4 matched budget: verified
- An independent re-implementation (training-shot cost, validation-mean selection, ties broken by lower cost) reproduces **all 15 Table 13 cells**: the configuration and the test accuracy.
- The phrase "SPSA at low budgets, QKM at higher budgets" is correct for the three datasets and the budget grid used, and must not be generalised.
- **Unequal seeds (D12, Moderate).** For COBYLA at L = 1 (P = 8), every seed stopped early (60–92 evaluations). As a result there is no checkpoint at 100, and the checkpoint at 75 exists for only 3, 5 and 6 of 10 seeds on Digits, WBCD and Wine. These configurations enter the candidate pool with survivor-biased means. None of them is selected in Table 13, so no reported number changes.
- **COBYLA checkpoint semantics (D13, Moderate).** For COBYLA, "checkpoint k" is the **k-th trial point evaluated, not the best point found so far**. This disadvantages COBYLA in E4/E5. The manuscript defines the checkpoint but does not discuss this consequence.

### 6.8 E5: verified
- **R_QC:** 480 cells, and R equals accuracy ratio ÷ cost ratio to 4e-16.
  - corr(ln R, ln cost ratio) = **−0.99986**; the manuscript reports −0.9999.
  - The accuracy ratio explains 0.03% of the variance of ln R.
  - The paired bootstrap uses a single index vector.
- **Ψ_R:** 93 pairs, 9 undefined.
  - Recomputed values match to 4e-15.
  - 31 bootstrap intervals exclude 0, and 28 pairs are resolved; every resolved pair also meets conditions (a)–(c).
  - No duplicate checkpoint rows exist for the same key, and checkpoint seed alignment is asserted in code.

### Stage 5: hardware assumptions
- **Fez gate time (D14, Minor).** The 68 ns value for `ibm_fez` is **verified against the cited source**. AbuGhanem, arXiv:2410.00916v1, Table 4 caption: "As of July 4, 2024 … median CZ error of 2.848×10⁻³, and a median gate time of 68 ns".
  - The value is a **median** taken from a **secondary compilation** of IBM calibration data. It is not the authors' own measurement and not IBM's own record.
  - That paper is now published in *The Journal of Supercomputing* 81:687 (2025), doi:10.1007/s11227-025-07047-7. The bib entry still cites the arXiv version. It should be updated, and the published Table 4 checked.
  - An independent later report gives the same 68 ns CZ duration on ibm_fez (arXiv:2512.19420, appendix A.5). This is corroboration only, not the cited source.
- **Other timings (D15, Minor).** t_1q, reset, readout, t_load and t_cl are **assumptions**, and Table 4 labels them so. Compilation overhead and parameter binding are not modelled separately; they are folded into t_load. Table 4 should say this explicitly.

### Stage 3/4: number traceability
- 202 result macros appear in the text.
  - 49 were independently recomputed and match.
  - 7 are correct but have a wording or definition problem.
  - 146 are produced by the v3 pipeline but were not separately recomputed. See `result_traceability_report.md`.
- Hand-typed result numbers in the prose:
  - "26%" in the highlights is 25.7 rounded.
  - "below 5%" in the abstract is MAPE 4.5.
  - "three orders of magnitude" is consistent with Table 9 (individual 15,877 s vs 21.7 s).
  - All are traceable, but "up to" mislabels means (D3).

---

## 2. Discrepancy list

| ID | Severity | Location | Discrepancy | Required correction | Rerun? |
|---|---|---|---|---|---|
| D1 | **Critical** | Abstract; highlight 5; Discussion RQ2; Conclusion | "Strategy ordering held across the 72-cell grid" / "strategy conclusions survive". Actual: C1 and C2 hold everywhere; async+session is fastest or within 1% in 71/72 (strictly fastest in 33/72 because of exact ties); C4 holds in only 8/12 and fails at 1 s latency. | State precisely which conclusions held and where C4 fails. Do not imply async+session is universally fastest. | No |
| D2 | **Major** | Abstract; Sec. 7.1; highlights; Discussion | The Eq. (3) "underestimation" and the Eq. (4) agreement are consequences of the assumed t_load built into the DES (verified to 1e-14). They are not empirical findings. | Reframe as a sensitivity of closed-form models to an omitted overhead term under assumed parameters. Present the Eq. (4) agreement as an internal-consistency check. Keep the numbers. | No |
| D3 | **Major** | Abstract ("up to 25.7%", "below 5%"); highlight ("up to 26%") | 25.7% is a **mean** (MAPE at t_sub = 10 ms, a-posteriori counts). The largest single-run error is 45.4%. The Eq. (4) MAPE of 4.5% has single-run errors up to 18%. | Use "mean absolute error of 25.7% (individual runs up to 45%)" and similar wording. | No |
| D4 | **Major** | Sec. 7.3, Table 11 asterisks, Discussion RQ3 | The Holm family for E3 is 48 tests: each quantum model against all 4 classical models. The hypothesis of interest is the 12 comparisons against the validation-selected classical model. With Holm over 12, the kernel is significantly below the RBF-SVM on **all three** datasets (adjusted p = 0.045, 0.042, 0.0055). With 48, only Digits is significant. "Not significantly different on two of three tasks" therefore depends on the family. Symmetric tuning uses a family of 9, which is inconsistent. | Define the primary family before looking at results (12: vs the validation-selected model) and report the 48 as secondary. State that the kernel gap is small (−0.009 to −0.015) and borderline. Make the families consistent. | No (recomputation only) |
| D5 | **Critical (author)** | Declarations | Repository/DOI not created; CRediT not supplied; AI statements not confirmed; real Elsevier class not compiled. | Author actions; Stage 9. | No |
| D6 | Moderate | Methods, statistics | The percentile bootstrap over 10–20 seeds is known to under-cover. | Use BCa intervals, or state the limitation and keep the t-intervals as a sensitivity check. | No (recomputation) |
| D7 | Moderate | Sec. 7.1, Table 7 | The COBYLA MAPE denominator (a-priori count) is not stated, and the early-stop cause is not named. | State the definition (with the standard-MAPE value, 6.4%) and the trust-region stopping cause. | No |
| D8 | Minor | Table 8 caption; Sec. 5 | The Eq. (3) MAPE uses a-posteriori counts. The DES t_shot averages over M settings (≤ 0.8%). | Add both to the caption and methods. | No |
| D9 | Moderate | Sec. 5, Table 4 | Session semantics with W > 1; traces from one run; inference not in the DES. | State these as modelling assumptions. | No |
| D10 | Minor | Sec. 6 / Table 4 | The depolarising p convention differs from IBM's error-per-gate. | State the conversion (r = 0.8·p for 2 qubits). | No |
| D11 | Moderate | tests/ | Unit-test gaps (§6.5). | Add tests for the uncovered items in Phase 2; report the test inventory. | No |
| D12 | Moderate | Sec. 7.4 | COBYLA L1 checkpoint-75 configurations have 3–6 seeds. | Require complete seeds for E4 candidates, or flag them; verify Table 13 is unchanged (it is). | Recompute E4 only |
| D13 | Moderate | Sec. 6.4/7.4 | The COBYLA checkpoint is the k-th trial point, not the incumbent. | State this and its consequence. Optionally add an incumbent-based sensitivity curve. | Optional recomputation |
| D14 | Minor | bib, Table 4 | AbuGhanem is cited as arXiv; it is now published. Wording "calibration of 4 Jul 2024" should read "median, as compiled in". | Update the reference and wording. | No |
| D15 | Minor | Table 4 | Compilation overhead and parameter binding are folded into t_load without saying so. | Add a row note. | No |
| D16 | Moderate | Related work | FGCS positioning: 3 FGCS papers are cited, 2 of them with incomplete metadata. 4 further verified FGCS papers are directly relevant. iQuantum (a DES toolkit for quantum clouds, *SPE* 2024) is not cited although it is the closest DES work. | Add verified FGCS references (`fgcs_citation_candidates.md`) and iQuantum. Fix metadata. | No |
| D17 | Minor | E1 kernel rows | `shots_counted` was not recorded. | State this; kernel shots follow S × circuits by construction. | No |
| D18 | Minor | tests, file names | Stale equation numbers in test names (eq8, eq11) and figure file names (fig04_eq11…). | Rename; no content effect. | No |

**Phase 2 needs no experiment reruns.** D4, D6, D12 and D13 require recomputation from the existing raw data only. Under the master prompt's rule 6, no new experiment is justified by this audit.

## 3. Items requiring author decision before Phase 2
1. **Primary Holm family for RQ3 (D4).** Recommended: 12 comparisons against the validation-selected classical model (primary), with the 48 reported as secondary.
2. **Bootstrap interval type (D6).** Recommended: BCa for the reported intervals, with percentile and t-intervals in the supplement.
3. **E4 candidate rule (D12).** Recommended: require all 10 seeds.
4. **Additional FGCS references.** Which of the verified candidates to include.
