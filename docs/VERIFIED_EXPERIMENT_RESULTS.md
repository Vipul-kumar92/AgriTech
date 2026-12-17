# Verified Experiment Results

**Dataset:** `ml/data/processed/cleaned_crop_yield.csv` (`19,407` rows, `54` crops, `30` states/UTs, `6` seasons, years `1997–2020`).  
**Dataset SHA-256 Checksums:**  
- Raw (`ml/data/raw/crop_yield.csv`): `ab9bc356b1f8107d490376cec24450a0e2906322ad25788ab22fb32537ab1f8f`  
- Processed (`ml/data/processed/cleaned_crop_yield.csv`): `a5f2180b947bbe4dec0e2c6187e45f1ad6b03e495b8f484415ca992f0c8578df`  
**Random Split Configuration:** `train_test_split(..., test_size=0.20, random_state=42)` → **`15,525` training records**, **`3,882` holdout test records**.  
**Preprocessing Isolation:** `ColumnTransformer` (`OneHotEncoder(handle_unknown='ignore', sparse_output=False)` on `['Crop', 'Season', 'State']`; `StandardScaler()` on `['Area', 'Annual_Rainfall', 'Fertilizer_per_Ha', 'Pesticide_per_Ha', 'Crop_Year']`) fitted solely on `X_train` inside `Pipeline`.  
**Environment & Run Provenance:** Python `3.13.4`, Scikit-Learn `1.8.0`, XGBoost `3.4.1`, NumPy `2.4.3`, Pandas `3.0.1`, Joblib `1.5.3`; final pipeline run `2026-12-17T14:12:15.690880` (`ml/models/metadata.json`). Prior `2026-09-21` artifacts and the exploratory chronological JSON (`ml/models/archive/chronological_validation_exploratory_2026-12-17.json`) are archived under `ml/models/archive/`.

> **Random-Split Tuning Scope:** In the 80:20 random-split experiment below, **only Random Forest Regressor** received hyperparameter optimization (`RandomizedSearchCV`, `n_iter=8`, `cv=3`). The other five algorithms were benchmarked at fixed baseline parameters and did **not** receive equivalent tuning.

---

## 1. Baseline Regression Benchmark (`random_state=42`, Random 80/20 Split)

All six baseline runs reproduced **identically** to 4 decimal places (`R²`, `MAE`, `RMSE`) against stored `ml/models/model_comparison.csv`:

| Algorithm Architecture | Train $R^2$ | Test $R^2$ | Test MAE (t/ha) | Test RMSE (t/ha) | Test MAPE ($y > 0.05$, $n=3,876$) | Test MAPE (All $n=3,882$) | 5-Fold CV $R^2$ on Train ($N=15,525$) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Random Forest Regressor** (`n_estimators=100, max_depth=20`) | 0.9809 | **0.8071** | 1.0109 | **4.8985** | 66.59% | 72.23% | **0.9044 ± 0.0334** |
| **Extra Trees Regressor** (`n_estimators=100, max_depth=20`) | 0.9875 | 0.8016 | **0.9621** | 4.9682 | **65.71%** | **71.69%** | 0.8967 ± 0.0518 |
| **XGBoost Regressor** (`n_estimators=100, max_depth=6, lr=0.1`) | 0.9659 | 0.7843 | 1.2550 | 5.1796 | 78.28% | 84.69% | 0.8945 ± 0.0394 |
| **Gradient Boosting Regressor** (`n_estimators=100, max_depth=5`) | 0.9557 | 0.7504 | 1.3745 | 5.5718 | 87.10% | 93.76% | 0.8852 ± 0.0362 |
| **Decision Tree Regressor** (`max_depth=15`) | 0.9817 | 0.6045 | 1.2922 | 7.0144 | 83.32% | 90.43% | 0.8325 ± 0.0610 |
| **OLS Linear Regression** | 0.6880 | 0.5779 | 2.4819 | 7.2463 | 152.88% | 157.37% | 0.6799 ± 0.0287 |

> **MAPE Exclusion Note:** `calculate_mape()` in `ml/training/train_and_evaluate.py` applies `mask = y_true > 0.05` and divides by `sum(mask)` (`3,876` eligible holdout observations, excluding `6` observations with `0 < y <= 0.05 t/ha`). Unfiltered MAPE (`n = 3,882`) is shown explicitly alongside it for completeness.

---

## 2. Hyperparameter Optimization (`RandomizedSearchCV` on Random Forest Only)

- **Configuration:** `RandomizedSearchCV(n_iter=8, cv=3, scoring='r2', random_state=42)` on `X_train, y_train` (`15,525` rows).
- **Search Space:** `n_estimators` $\in \{100, 150, 200\}$, `max_depth` $\in \{15, 20, 25, \text{None}\}$, `min_samples_split` $\in \{2, 5, 8\}$, `min_samples_leaf` $\in \{1, 2, 4\}$.
- **Selected Parameters:** `n_estimators=200`, `max_depth=None`, `min_samples_split=2`, `min_samples_leaf=1`.
- **Reproduced Champion Performance (matches `ml/models/crop_yield_model_v1.0.joblib` & `metadata.json`):**
  - **Train Metrics ($n = 15,525$):** $R^2 = 0.9878$, $\text{MAE} = 0.2674\text{ t/ha}$, $\text{RMSE} = 1.3294\text{ t/ha}$.
  - **Holdout Test Metrics ($n = 3,882$):** $R^2 = 0.8147$, $\text{MAE} = 0.8219\text{ t/ha}$, $\text{MSE} = 23.0492$, $\text{RMSE} = 4.8010\text{ t/ha}$.
  - **Holdout MAPE:** `33.76%` (`y > 0.05`, $n = 3,876$, `6` excluded); `36.69%` across all $3,882$ test rows.
  - **Cross-Validation Breakdown (Training Split $N = 15,525$ Only — Not Independent Test Performance):**
    - **Baseline 5-Fold CV (`RandomForestRegressor`, `n_estimators=100, max_depth=20`):** `0.9044 ± 0.0334`.
    - **`RandomizedSearchCV` 3-Fold `best_score_`:** `0.9080`.
    - **Post-Selection Tuned 5-Fold CV (`n_estimators=200, max_depth=None`):** `0.9054 ± 0.0345` *(may be optimistically biased because `RandomizedSearchCV` already used `X_train` to select hyperparameters; never report as independent holdout performance)*.
- **Untuned vs. Tuned Random Forest Comparison:** Removing `max_depth=20` and doubling `n_estimators` from `100` to `200` improved Test $R^2$ (`0.8071 → 0.8147`, $+0.0076$), lowered Test MAE by `18.7%` (`1.0109 → 0.8219 t/ha`), and reduced filtered MAPE from `66.59%` to `33.76%`, while widening the train-test $R^2$ gap from `0.1738` to `0.1731` (indicating near-interpolation on training folds).

---

## 3. Strict Chronological (Temporal) Validation Experiment

Saved to `ml/models/chronological_validation.json` (generated `2026-12-17T14:12:15.632400`). To guarantee **strict temporal model-selection isolation**, preprocessing (`ColumnTransformer`), baseline fitting, and `RandomizedSearchCV` (`n_iter=8, cv=3`) ran **exclusively on `Crop_Year <= cutoff_year`**; future observations (`Crop_Year > cutoff_year`) were never used during hyperparameter selection. Tuning 3-fold CV scores and future-year test evaluations are reported separately.

> **Prior Exploratory Chronological Results & Protocol Note:** Neither the earlier exploratory run nor the strict temporal validation uses nested CV; strict temporal validation performs a single-level 3-fold `KFold(shuffle=True)` `RandomizedSearchCV` strictly inside `Crop_Year <= cutoff_year` followed by single-pass evaluation on future years. An earlier chronological check ([chronological_validation_exploratory_2026-12-17.json](file:///d:/AgriTech/ml/models/archive/chronological_validation_exploratory_2026-12-17.json)) reused `RF(max_depth=None, n_estimators=200)` selected on the random 80:20 training split (which contained future-year observations) and is preserved in Subsection 3C below **strictly labeled exploratory**.

### A. Split 1: Train `1997–2015` ($N=15,182$) → Test `2016–2020` ($N=4,225$)

**Phase 1 — Tuning Within Training Years (`Crop_Year <= 2015` Only, 3-Fold CV):**
- `Random Forest Regressor`: 3-fold CV $R^2 = 0.8988$ (`n_estimators=200, max_depth=None, min_samples_split=2, min_samples_leaf=1`)
- `Extra Trees Regressor`: 3-fold CV $R^2 = 0.8987$ (`n_estimators=200, max_depth=25, min_samples_split=8, min_samples_leaf=1`)
- `XGBoost Regressor`: 3-fold CV $R^2 = 0.9002$ (`subsample=0.8, n_estimators=200, max_depth=8, learning_rate=0.15`)

**Phase 2 — Out-of-Time Evaluation (`2016–2020`, $N=4,225$):**

| Model Configuration | Selection Scope | Test $R^2$ | Test MAE (t/ha) | Test RMSE (t/ha) | Test MAPE ($y > 0.05$) |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **Extra Trees (`max_depth=20, n_estimators=100`)** | Baseline | **0.8442** | 1.1392 | **4.9096** | 51.68% |
| **Extra Trees (Strict Temporal Tuned `<=2015`)** | Tuned on `<=2015` | 0.8395 | **1.1287** | 4.9835 | 46.64% |
| **RF Baseline (`max_depth=20, n_estimators=100`)** | Baseline | 0.8190 | 1.2938 | 5.2917 | 62.19% |
| **XGBoost (Strict Temporal Tuned `<=2015`)** | Tuned on `<=2015` | 0.8164 | 1.1336 | 5.3301 | **42.56%** |
| **RF (Strict Temporal Tuned `<=2015`)** | Tuned on `<=2015` | 0.8146 | 1.1413 | 5.3563 | 46.97% |
| **RF Baseline (`d=20`, without `Crop_Year`)** | Baseline Ablation | 0.8080 | 1.3367 | 5.4510 | 61.52% |
| **XGBoost Baseline (`lr=0.1, d=6`)** | Baseline | 0.8066 | 1.4716 | 5.4705 | 80.38% |
| **Gradient Boosting (`d=5, n=100`)** | Baseline | 0.8010 | 1.5697 | 5.5496 | 89.25% |
| **Decision Tree (`max_depth=15`)** | Baseline | 0.7569 | 1.4783 | 6.1332 | 66.51% |
| **OLS Linear Regression** | Baseline | 0.6456 | 2.7389 | 7.4061 | 167.45% |

### B. Split 2: Train `1997–2016` ($N=16,208$) → Test `2017–2020` ($N=3,199$)

**Phase 1 — Tuning Within Training Years (`Crop_Year <= 2016` Only, 3-Fold CV):**
- `Random Forest Regressor`: 3-fold CV $R^2 = 0.9061$ (`n_estimators=200, max_depth=None, min_samples_split=2, min_samples_leaf=1`)
- `Extra Trees Regressor`: 3-fold CV $R^2 = 0.9136$ (`n_estimators=200, max_depth=None, min_samples_split=2, min_samples_leaf=1`)
- `XGBoost Regressor`: 3-fold CV $R^2 = 0.8998$ (`subsample=0.8, n_estimators=200, max_depth=8, learning_rate=0.15`)

**Phase 2 — Out-of-Time Evaluation (`2017–2020`, $N=3,199$):**

| Model Configuration | Selection Scope | Test $R^2$ | Test MAE (t/ha) | Test RMSE (t/ha) | Test MAPE ($y > 0.05$) |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **Extra Trees (Strict Temporal Tuned `<=2016`)** | Tuned on `<=2016` | **0.8313** | **0.8899** | **5.2704** | **36.19%** |
| **Extra Trees (`max_depth=20, n_estimators=100`)** | Baseline | 0.8284 | 1.1316 | 5.3158 | 49.63% |
| **RF Baseline (`max_depth=20, n_estimators=100`)** | Baseline | 0.8052 | 1.2412 | 5.6633 | 56.45% |
| **XGBoost Baseline (`lr=0.1, d=6`)** | Baseline | 0.7932 | 1.4605 | 5.8353 | 78.12% |
| **RF Baseline (`d=20`, without `Crop_Year`)** | Baseline Ablation | 0.7917 | 1.3125 | 5.8563 | 56.13% |
| **XGBoost (Strict Temporal Tuned `<=2016`)** | Tuned on `<=2016` | 0.7879 | 1.1165 | 5.9102 | 44.12% |
| **RF (Strict Temporal Tuned `<=2016`)** | Tuned on `<=2016` | 0.7868 | 1.1529 | 5.9254 | 56.42% |
| **Gradient Boosting (`d=5, n=100`)** | Baseline | 0.7812 | 1.5793 | 6.0033 | 86.56% |
| **Decision Tree (`max_depth=15`)** | Baseline | 0.7411 | 1.4512 | 6.5303 | 64.52% |
| **OLS Linear Regression** | Baseline | 0.6291 | 2.7461 | 7.8155 | 157.35% |

> **Critical Research Finding:** Under strict temporal isolation, `ExtraTreesRegressor` (both baseline `0.8442` on `2016–2020` and strictly tuned `0.8313`, `MAE = 0.8899` on `2017–2020`) outperforms both baseline and temporally tuned `RandomForestRegressor` (`0.7868` on `2017–2020`). On `2017–2020`, `RandomForestRegressor` with unconstrained `max_depth=None` performs worse in $R^2$ (`0.7868`) than its constrained `max_depth=20` baseline (`0.8052`), indicating temporal overfitting despite higher training CV scores.

### C. Preserved Exploratory Chronological Run (`2017–2020`, Archived — Non-Isolated Parameter Selection)
Preserved from [chronological_validation_exploratory_2026-12-17.json](file:///d:/AgriTech/ml/models/archive/chronological_validation_exploratory_2026-12-17.json) for historical traceability only (**exploratory**: `RF d=None, n=200` hyperparameters originated from random-split tuning containing future years, not independent temporal selection or nested CV):
- `Random Forest Regressor (Tuned d=None, n=200)`: `R² = 0.7868`, `MAE = 1.1529`, `RMSE = 5.9254`, `MAPE (>0.05, n=3,199) = 56.42%`.
- `Random Forest Regressor (Tuned Config, No Crop_Year)`: `R² = 0.7728`, `MAE = 1.2353`, `RMSE = 6.1172`, `MAPE (>0.05, n=3,199) = 60.33%`.

---

## 4. Feature Attribution: Gini MDI vs. Holdout Permutation Importance (`n_repeats=10`)

Evaluated directly on `ml/models/crop_yield_model_v1.0.joblib` over holdout test set `X_test` ($N = 3,882$):

| Feature | MDI Share (%) *(Tree Split Impurity)* | Permutation $R^2$ Drop (Mean ± SD) | Permutation Normalized Share (%) | Permutation MAE Increase (t/ha, Mean ± SD) |
| :--- | :---: | :---: | :---: | :---: |
| **`Crop`** | 66.77% | **1.6535 ± 0.0717** | 76.20% | +5.2778 ± 0.0688 |
| **`State`** | 14.83% | **0.2185 ± 0.0177** | 10.07% | +1.0117 ± 0.0415 |
| **`Area`** | 8.84% | **0.1871 ± 0.0229** | 8.62% | +0.9296 ± 0.0407 |
| **`Annual_Rainfall`** | 4.10% | **0.0429 ± 0.0079** | 1.98% | +0.3295 ± 0.0208 |
| **`Season`** | 1.00% | **0.0373 ± 0.0048** | 1.72% | +0.2329 ± 0.0177 |
| **`Crop_Year`** | 1.58% | **0.0176 ± 0.0056** | 0.81% | +0.1399 ± 0.0166 |
| **`Pesticide_per_Ha`** | 1.61% | 0.0071 ± 0.0096 | 0.33% | +0.0278 ± 0.0177 |
| **`Fertilizer_per_Ha`** | 1.25% | 0.0060 ± 0.0092 | 0.28% | +0.0394 ± 0.0177 |

> **Interpretation Caveat:** MDI reflects training-set impurity reduction and is non-causal. Holdout permutation importance confirms `Crop`, `State`, and `Area` dominate predictive reliance (`>94%` combined $R^2$ drop), elevates `Season` ahead of `Crop_Year` and chemical rates, and shows `Pesticide_per_Ha` / `Fertilizer_per_Ha` $R^2$-drop error bars (`±0.0096`, `±0.0092`) crossing zero on held-out test variance.
