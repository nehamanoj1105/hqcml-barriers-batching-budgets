# Experiment verification report (v4)

No experiment was re-executed in v4: the audit found no implementation error that required one. Every check below is either a recomputation from existing raw outputs with independent audit code, or a re-execution of the deterministic analysis pipeline. The earlier re-executions are recorded in `../FGCS_FINAL_REVISION/deliverables/03_experimental_verification_report.md`: 420 QKM reruns, 720 symmetric-tuning runs, 8,640 sensitivity DES runs, E4/E5 run twice.

| Exp. | Check | Result |
|---|---|---|
| Simulator | Full-unitary reference: n = 2–4, L = 1–3, four noise settings, 36 cases | Max expectation error 8.9e-16; kernel fidelity error 4.4e-16; density matrix valid; shot sampler unbiased with correct variance |
| Simulator | Noisy kernel vs reference (new unit test) | Pass (1e-12) |
| E1 | Count formulas | PS 432/432, SPSA 432/432; COBYLA 351/432 a priori, 432/432 a posteriori; kernel exact |
| E1 | COBYLA mechanism | Over-run: SciPy raises maxfun to P + 2 (72 runs). Early stop: trust-region radius reaches its lower bound (9 runs, I = 50, P = 4). Confirmed by direct SciPy probe and a unit test. |
| E1 | Eq. (3) MAPE | 25.66 / 14.39 / 9.52 / 3.93% reproduced with a-posteriori counts; max single run 45.4% |
| E1/E2 | DES vs Eq. (3) identity | Deterministic DES with t_load = 0 equals Eq. (3) to 7.9e-14; with t_load on, the gap equals I·N_it·t_load to 2.1e-14 (circularity documented) |
| E2 | Key comparison | 24 contrasts, 23 significant (Holm); means match to 4.6e-16 |
| E2 | Batching, worker and session speed-ups | 9 batching/worker values and the session range recomputed from raw: match |
| E2-S | Sensitivity grid (72 cells) | C1 72/72; C2 36/36; C3 strict 33/72, tied 69/72, within 1% 71/72; C4 8/12 (fails at 1 s); worker order 12/12; 252 tests, 208 significant |
| E3 | Splits and leakage | Stratified 60/20/20; preprocessing fitted on training data only (unit test); validation-only selection |
| E3 | QKM sampling | Stratified in 420/420 runs (max class-fraction deviation 0.0034) |
| E3 | Accuracy means and BCa intervals | 24 quantum and 12 classical means match; BCa endpoints within 0.003 of independent scipy BCa |
| E3 | Primary-family tests | Recomputed: 12/12 significant; kernel Holm p = 0.045 / 0.042 / 0.005 |
| E3 | Accounting | QKM inference share 79.3 / 57.8 / 70.8%; VQC 0.3–6.7%; circuits per prediction 120 / 106 / 120 |
| E3 | Symmetric tuning | Selection on validation only; 9/9 significant vs classical; gain over pilot not significant |
| E3 | Final vs checkpoint records | 1,410 coinciding records are independent re-evaluations (identical circuits; test accuracy identical in only 35%), not duplicates |
| E4 | Table 13 | Independent re-implementation with the complete-seed rule: 15/15 cells identical to the manuscript |
| E4 | Complete-seed rule | 3 configurations excluded (COBYLA L1 it75: 3, 5, 6 seeds); no selection changed |
| E5 | R_QC | 480 cells; identity R = accuracy ratio / cost ratio holds to 4e-16; corr(ln R, ln cost ratio) = −0.99986; rankings and τ recomputed |
| E5 | Ψ_R | 93 pairs, 9 undefined; values recomputed to 4e-15; 31 CIs exclude 0; 28 resolved (depth 7/9, iterations 16/39, shots 5/36) |
| All | Determinism | `run_all_v4.sh` rebuilt `results_macros.tex` byte-identically |
| All | Raw-data integrity | v1 and v2 frozen checksums OK; v3 raw checksums OK; v2 files in `raw/` byte-identical to the frozen copies |

## Failures
None. No experiment failed to reproduce.

The only non-identical reproduction is the one already documented in v3. Pilot-candidate VQC test accuracies differ by evaluation shot noise, mean 0.015, because the random stream is consumed by checkpoint evaluation. Parameters and circuit counts are identical.
