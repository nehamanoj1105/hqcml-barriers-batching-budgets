# Reviewer A: quantum machine-learning specialist (internal, adversarial review of v4)

**Scope assessed:**
- quantum simulator correctness
- optimiser implementation
- circuit and shot accounting
- noise modelling
- quantum kernel methodology
- fairness of the classical comparisons
- validity of the quantum-related conclusions

## 1. Major concerns
1. **Scale of the quantum experiments.** The main noisy results use 4 qubits, and the width sweep (n = 6, 8) uses readout noise only. At this size, simulation says nothing about trainability limits (barren plateaus), entanglement-induced noise accumulation or hardware-specific error structure. The paper states this clearly. Even so, a QML reader will regard the RQ3 conclusions as low-dimensional evidence only.
2. **Noise model realism.** The model has two-qubit depolarising noise after each CNOT and symmetric readout error. It has no amplitude damping, dephasing during idle time, coherent over-rotation, crosstalk or drift. Accuracy is almost insensitive to noise up to p₂ = 0.01 (Fig. 10). That is plausibly a property of this model at n = 4, not of devices. v4 now states the conversion between the Pauli-error convention and quoted average gate errors.
3. **The kernel conclusion is borderline.** In the primary family (12 tests), the kernel is significantly below the RBF-SVM on all three datasets. On WBCD and Wine, however, the adjusted p-values are 0.045 and 0.042; in a family of 48 they are 0.59 and 0.34; and in 10-seed subsamples the difference reappears in only 7–68% of cases. v4 reports all of this. The correct reading is "slightly below, not robustly distinguishable on two datasets". The text says so, but the abstract compresses it to "significantly but only slightly less accurate".
4. **Kernel design choices.** Only one fidelity feature map (an RY layer plus a CNOT ring) is tested. There is no bandwidth or projected-kernel variant and no tuning of the feature map. The classical RBF-SVM tunes C, while the kernel tunes C only, so tuning is not fully symmetric for the kernel.

## 2. Minor concerns
1. Finite-shot Gram matrices may not be positive semidefinite. The SVC accepts them, but the paper does not report how far the eigenvalues go negative.
2. The noisy Gram diagonal is fixed at 1, which slightly biases the noisy-kernel comparison. This is stated in the threats table.
3. COBYLA uses a fixed mini-batch while the other optimisers resample. This is stated, but it is a confound in the optimiser comparison.
4. COBYLA checkpoints are trial points, which disadvantages COBYLA in E4/E5. v4 states this; an incumbent-based sensitivity analysis is absent.
5. Evaluation noise (mean |Δ| = 0.015 between two shot-sampled evaluations of the same parameters) is comparable to several differences in the sweeps. v4 reports it.

## 3. Required corrections (status in v4)
| # | Correction | Status |
|---|---|---|
| A1 | Verify the simulator independently | **Done**: a full-unitary reference matches to 1e-15 (36 VQC cases plus kernel fidelity); 11 new unit tests |
| A2 | State the noise convention relative to device error rates | **Done** (Sec. 6.3) |
| A3 | Do not over-claim the kernel comparison | **Done** in the results and discussion: primary/secondary families, borderline wording, seed sensitivity |
| A4 | Explain the COBYLA count deviations by mechanism | **Done**: over-run (maxfun raised to P+2) and early stop (trust-region radius at its lower bound) |
| A5 | Report kernel Gram-matrix eigenvalues | **Not done** (minor; recommended for a revision) |
| A6 | Add a gate-noise width sweep or a projected-kernel variant | **Not done**: needs new experiments; listed as future work |

## 4. Questions likely in peer review
- Why four qubits? What simulation cost would n = 8 with gate noise require?
- Would a hardware-efficient ansatz with a different entangler change the optimiser ranking?
- Is the RBF-SVM's advantage explained by the PCA-4 projection that discards information equally for both models?
- How would amplitude-damping noise affect the kernel diagonal and the accuracy?
- Why is COBYLA's checkpoint defined by trial points rather than by the incumbent?

## 5. Assessment
**Simulator, accounting and statistics:** resolved. Independent checks pass, and the conclusions are worded within the evidence.

**Remaining weakness:** the quantum evidence is small-scale and uses a simplified noise model. This is disclosed, not hidden. For FGCS the quantum part is adequate as a workload generator. For a QML venue it would not be enough.

**Recommendation from this reviewer:** minor revision for FGCS, on condition that the abstract's kernel sentence is read together with the borderline qualification.
