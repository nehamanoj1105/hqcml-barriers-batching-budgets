# data/

**This directory contains no data files, on purpose.** All three datasets are the copies bundled with scikit-learn. `src/hqcml/data.py` loads them at run time, so no download and no redistribution is needed.

| Name in code | Dataset | scikit-learn loader | Task as used | Samples × features |
|---|---|---|---|---|
| `wbcd` | Wisconsin Diagnostic Breast Cancer | `load_breast_cancer` | malignant (+1) vs benign (−1) | 569 × 30 |
| `wine` | Wine recognition | `load_wine` | class 0 (+1) vs classes 1–2 (−1) | 178 × 13 |
| `digits` | Optical recognition of handwritten digits (8×8) | `load_digits` | digit 3 (+1) vs digit 8 (−1) | 357 × 64 |

## Provenance and licensing
- The datasets are the UCI Machine Learning Repository datasets as distributed with scikit-learn. **Licence terms are those of the original datasets and of scikit-learn.** The authors should confirm them and cite the original sources (UCI) in the data availability statement; see `FINAL_GITHUB_READINESS_REPORT.md` §H.
- The bundled copies can change between scikit-learn versions. The results were produced with scikit-learn 1.9.1.

## Substitution note
- An earlier plan named a Fashion-MNIST subset. It could not be downloaded in the offline environment and was **never run**.
- Digits 3-vs-8 was used in its place. The manuscript reports this substitution.

## Preprocessing (per seed; `make_split`)
1. Stratified split with `random_state = seed`: 20% test, then 25% of the remainder as validation. The result is a 60/20/20 split.
2. On the training split only, fit StandardScaler → PCA(n = number of qubits) → MinMaxScaler to [0, π].
3. Transform validation and test with the fitted objects, then clip them to [0, π].
4. Classical baselines also receive the full standardised features (`*_full`).

No preprocessed data is stored, because every split is regenerated from the seed.
