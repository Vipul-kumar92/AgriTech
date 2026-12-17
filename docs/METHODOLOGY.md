# Research Methodology

## 1. Problem Formulation
Crop yield estimation across heterogeneous Indian states is formulated as a supervised tabular regression problem predicting continuous yield $y \in (0, 250]\text{ tonnes/ha}$ from 3 categorical descriptors (`Crop`, `Season`, `State`) and 5 numerical variables (`Area`, `Annual_Rainfall`, `Fertilizer_per_Ha`, `Pesticide_per_Ha`, `Crop_Year`).

---

## 2. Data Cleaning & Preprocessing Protocol (`ml/preprocessing/clean_data.py`)
1. **Nominal Normalization:** Trim leading and trailing whitespace across `Crop`, `Season`, and `State`.
2. **Quality Audit:** Verify missing values (`0`) and exact duplicates (`0`).
3. **Target Unit Isolation:** Exclude all `172` `Coconut` records (`Crop != 'Coconut'`), because official DES-MoAFW tables report coconut in thousands of nuts (`median = 8,466.32 nuts/ha`) rather than metric tonnes.
4. **Feasibility Boundaries:** Retain rows satisfying `Area > 0`, `0 < Yield <= 250`, and non-negative `Annual_Rainfall`, `Fertilizer`, and `Pesticide`.
5. **Intensity Feature Construction:**
   $$\text{Fertilizer\_per\_Ha} = \frac{\text{Fertilizer (kg)}}{\text{Area (ha)}}, \qquad \text{Pesticide\_per\_Ha} = \frac{\text{Pesticide (kg)}}{\text{Area (ha)}}$$
   `Log_Area = ln(1 + Area)` is also archived in `cleaned_crop_yield.csv` for exploratory inspection, while `train_and_evaluate.py` passes raw `Area` directly because tree splits are invariant to monotonic transformations.

---

## 3. Anti-Leakage Split & Preprocessing Pipeline (`ml/training/train_and_evaluate.py`)
1. **Holdout Partition:** `train_test_split(X, y, test_size=0.20, random_state=42)` creates `15,525` training and `3,882` test observations before any transformation parameters are computed.
2. **Encapsulated `ColumnTransformer`:**
   - Categorical branch: `OneHotEncoder(handle_unknown='ignore', sparse_output=False)` maps unseen runtime categories to zero vectors.
   - Numerical branch: `StandardScaler()` fits training-fold mean and standard deviation only inside each training or CV split [14].

---

## 4. Candidate Models, Tuning & Validation Schemes
Six regression families were benchmarked on the identical 80/20 split and 5-fold shuffled cross-validation (`KFold(n_splits=5, shuffle=True, random_state=42)` on `X_train`):
1. `LinearRegression` (OLS baseline)
2. `DecisionTreeRegressor(max_depth=15, random_state=42)`
3. `RandomForestRegressor(n_estimators=100, max_depth=20, random_state=42)` [8]
4. `GradientBoostingRegressor(n_estimators=100, max_depth=5, random_state=42)` [9]
5. `ExtraTreesRegressor(n_estimators=100, max_depth=20, random_state=42)` [10]
6. `XGBRegressor(n_estimators=100, max_depth=6, learning_rate=0.1, random_state=42)` [11]

Only an explicitly supported candidate selected via `select_tuning_spec()` (`Random Forest Regressor`, `Extra Trees Regressor`, or `XGBoost Regressor`) undergoes `RandomizedSearchCV(n_iter=8, cv=3, scoring='r2', random_state=42)` on `X_train`. If another candidate (`LinearRegression`, `DecisionTreeRegressor`, `GradientBoostingRegressor`) ranks first, no surrogate estimator substitution occurs (`tuning_performed=False`, retaining the fitted baseline). In the primary random-split benchmark, **only the top baseline (`RandomForestRegressor`) received hyperparameter tuning** (`n_estimators=200, max_depth=None, min_samples_split=2, min_samples_leaf=1`); the remaining five models were evaluated strictly at baseline configurations and did not receive equivalent optimization.

Three distinct cross-validation metrics are tracked and strictly separated from independent holdout test scores:
1. **Baseline 5-Fold CV ($K=5$, `KFold(shuffle=True, random_state=42)` on `X_train`)** for each untuned candidate.
2. **`RandomizedSearchCV` 3-Fold `best_score_`** during hyperparameter search on `X_train`.
3. **Post-Selection 5-Fold CV on `X_train`** of the selected pipeline *(explicitly documented as potentially optimistically biased because `RandomizedSearchCV` already conditioned hyperparameter selection on `X_train`)*.

Two **supplemental validation & explainability controls** are integrated cleanly:
- **Strict Chronological (Temporal) Validation (`run_chronological_validation`):** Both preprocessing (`ColumnTransformer`) and `RandomizedSearchCV` tuning (`Random Forest`, `Extra Trees`, and `XGBoost`) run **strictly inside `Crop_Year <= cutoff_year`** (`2015` and `2016`), keeping future years `> cutoff_year` completely unseen until final evaluation (`ml/models/chronological_validation.json`). Tuning 3-fold CV scores and future-year metrics are reported separately, while preserving the original random 80:20 benchmark unchanged and archiving the earlier random-parameter chronological check (`ml/models/archive/chronological_validation_exploratory_2026-12-17.json`) as **exploratory**.
- **Feature Importance Guard & Permutation Complement:** `compute_feature_importance()` reports real Gini MDI weights (`RandomForestRegressor`, `feature_importances_`) or returns `available=False` when an estimator does not expose `feature_importances_` (no hardcoded fallback percentages). Holdout `sklearn.inspection.permutation_importance` (`n_repeats=10`, `random_state=42`) on `X_test` complements MDI without causal claims.
- **Emergency Bootstrap Isolation (`train_model.py`):** Full-dataset emergency fallback training (`crop_yield_model_emergency.joblib`, `metadata_emergency.json`) sets `is_emergency_bootstrap=True` and `holdout_metrics_available=False` so bootstrap artifacts are never reported as holdout-tested research models.

---

## 5. Evaluation Metrics
Holdout predictions are clipped at `>= 0` (`np.clip(y_pred, 0, None)`) during evaluation and scored via $R^2$, $\text{MAE}$, $\text{MSE}$, $\text{RMSE}$, and thresholded $\text{MAPE}$:
$$\text{MAPE}_{>0.05} = \frac{100}{|\mathcal{E}|} \sum_{i \in \mathcal{E}} \left|\frac{y_i - \hat{y}_i}{y_i}\right|, \quad \mathcal{E} = \{i : y_i > 0.05\}$$
On the `3,882` test observations, $|\mathcal{E}| = 3,876$ (`6` observations with `y <= 0.05 t/ha` are excluded). Unfiltered MAPE (`n = 3,882`) is also reported alongside thresholded MAPE for full transparency.

---

## 6. Verified External References
- [1] A. Sharma, A. Jain, P. Gupta, and V. Chowdary, "Machine Learning Applications for Precision Agriculture: A Comprehensive Review," *IEEE Access*, vol. 9, pp. 4843–4873, 2021, doi: `10.1109/ACCESS.2020.3048415`.
- [3] T. van Klompenburg, A. Kassahun, and C. Catal, "Crop yield prediction using machine learning: A systematic literature review," *Comput. Electron. Agric.*, vol. 177, p. 105709, 2020, doi: `10.1016/j.compag.2020.105709`.
- [4] J. W. Jones et al., "The DSSAT cropping system model," *Eur. J. Agron.*, vol. 18, no. 3–4, pp. 235–265, 2003, doi: `10.1016/S1161-0301(02)00107-7`.
- [6] R. K. Mall, A. Gupta, S. Singh, R. S. Singh, and L. S. Rathore, "Impact of climate change on Indian agriculture: A review," *Climatic Change*, vol. 78, pp. 445–478, 2006, doi: `10.1007/s10584-005-9042-x`.
- [8] L. Breiman, "Random Forests," *Machine Learning*, vol. 45, no. 1, pp. 5–32, 2001.
- [9] J. H. Friedman, "Greedy function approximation: A gradient boosting machine," *Annals of Statistics*, vol. 29, no. 5, pp. 1189–1232, 2001.
- [10] P. Geurts, D. Ernst, and L. Wehenkel, "Extremely randomized trees," *Machine Learning*, vol. 63, no. 1, pp. 3–42, 2006, doi: `10.1007/s10994-006-6226-1`.
- [11] T. Chen and C. Guestrin, "XGBoost: A scalable tree boosting system," in *Proc. ACM SIGKDD*, 2016, pp. 785–794.
- [12] F. Pedregosa et al., "Scikit-learn: Machine learning in Python," *JMLR*, vol. 12, pp. 2825–2830, 2011.
- [13] G. Louppe, L. Wehenkel, A. Sutera, and P. Geurts, "Understanding variable importances in forests of randomized trees," *NeurIPS 26*, 2013, pp. 431–439.
- [14] S. Ramírez-Gallego et al., "A survey on data preprocessing for data stream mining: Current status and future directions," *Neurocomputing*, vol. 239, pp. 39–57, 2017, doi: `10.1016/j.neucom.2017.01.078`.
- Upstream Dataset Mirror: `https://raw.githubusercontent.com/Aswins10/Agricultural-Crop-Yield-in-Indian-States-Dataset/main/crop_yield.csv`
- Weather Telemetry Endpoint: Open-Meteo Forecast API (`https://api.open-meteo.com`)
