# Limitations and threats to validity

## Construct validity
- **No QPU execution.** Every "time" is one of three things: analytical, DES-modelled under assumed parameters, or host-measured. Host time spent simulating circuits says nothing about QPU time.
- **Assumed device timings.** Only t_2q (68 ns) comes from the manuscript (ibm_fez, Table 3). The values t_1q, t_reset, t_readout and the 0.5 ms per-circuit load time are assumptions. The size of the Eq. 11 error in E1 is driven almost entirely by t_load (ablation), so its magnitude is assumption-dependent. Its direction is not: any per-circuit overhead that Eq. 11 omits causes underestimation.
- **Serial gate timing.** t_shot sums gate durations with no gate parallelism. This over-estimates circuit duration, but the effect is small next to reset and readout.
- **Noise model.**
  - Gate noise is local two-qubit depolarising after each CNOT; readout error is symmetric. Single-qubit gate errors, coherent errors, crosstalk, T1/T2 relaxation and drift are not modelled.
  - Noisy (density-matrix) runs use n = 4 only. The qubit sweep (n = 4, 6, 8) uses readout noise only.
- **Kernel shortcuts.**
  - The noisy QKM Gram diagonal is fixed to 1 (convention 3).
  - N_train is capped at 120 for compute reasons.
- **Fashion-MNIST** could not be downloaded; Digits 3 vs 8 replaces it.

## Internal validity
- **Asymmetric tuning.**
  - Quantum optimiser hyperparameters were chosen once, on WBCD pilot seeds, and reused on every dataset.
  - Classical models were tuned per seed and per dataset (4 candidates each).
  - The pilot's best SPSA gain (a = 1.5) lay at the edge of its grid.
  - All of this favours the classical baselines in E3. E4 partly compensates by selecting among quantum configurations on validation data.
- **COBYLA** optimises on a fixed mini-batch of B = 32 points, whereas PS and SPSA resample a mini-batch each iteration.
- **DES strategy comparisons** use independent random streams per strategy, so seed pairing is not meaningful there. Mann–Whitney tests were used.
- **Equal traces.** SPSA and COBYLA have identical per-barrier traces (100 × 32 circuits), so their DES results are identical by construction.
- **"Parallel" strategy.** It was not combined with a reserved session, which is why it can be slower than "session" at a high queueing delay.

## Statistical conclusion validity
- **Seed counts.** 10 seeds per OFAT condition, 20 at the baseline.
- **Wilcoxon floor.** With n = 10, the smallest attainable Wilcoxon p is 0.002. Under Holm correction across 162 contrasts, no Wilcoxon result can reach significance. Paired-t results with Holm correction are reported alongside and labelled as such.
- **Indicator uncertainties.** Eq. 15 and Eq. 17 propagate the standard errors of seed means. Bootstrap CIs (2,000 resamples) are given for comparison.
- **E4 selection.** Configurations were chosen by mean validation accuracy over the same seeds whose test accuracies are reported. Test data were never used for selection.

## External validity
- **Problem size.** Small tabular and image tasks, n ≤ 8 qubits, one ansatz family, one feature map.
- **No advantage claim.** No statement about larger problems, other architectures or real hardware follows from these results.
- **Indicator findings.** The R_QC and Ψ_R behaviour is shown for these models, datasets and cost definitions. It is evidence about the indicators' sensitivity, not a general proof.

## What was not executed
- Real-hardware runs, GPU state-vector timing, and noisy simulation at n ≥ 6.
- Fashion-MNIST.
- Energy or monetary cost measures, which the manuscript recommends for R_QC and for which no data exist here.
