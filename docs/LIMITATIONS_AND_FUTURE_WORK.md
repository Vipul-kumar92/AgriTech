# Study Limitations & Future Work

## 1. Dataset & Modeling Limitations
1. **Upstream `Yield` Aggregation Discrepancy:** In `ml/data/raw/crop_yield.csv` (and preserved `cleaned_crop_yield.csv`), the recorded `Yield` column diverges from `Production / Area` by `> 0.1` in `7,093` out of `19,407` rows (`36.55%`) and by `> 10%` relative error in `6,209` rows (`31.99%`). Downstream regression models predict the upstream `Yield` metric rather than a clean recomputed `sum(Production) / sum(Area)` ratio.
2. **Temporal Instability & Unconstrained Tree Overfitting:** On random 80/20 splits, Tuned Random Forest (`max_depth=None, min_samples_leaf=1`) reaches `Train R² = 0.9878` vs `Test R² = 0.8147`. When evaluated under strict chronological validation (`Train 1997–2016`, `Test 2017–2020`, with `RandomizedSearchCV` restricted to `Crop_Year <= 2016`), Tuned RF drops to `R² = 0.7868` (`MAE = 1.1529 t/ha`), performing worse than depth-constrained `RandomForest` (`R² = 0.8052`), baseline `ExtraTrees` (`R² = 0.8284`), and strictly tuned `ExtraTrees` (`R² = 0.8313`, `MAE = 0.8899 t/ha`).
3. **Asymmetric Random-Split Hyperparameter Tuning:** In the primary random 80:20 experiment, only `RandomForestRegressor` received `RandomizedSearchCV` (`n_iter=8, cv=3`), whereas `ExtraTrees`, `XGBoost`, and `GradientBoosting` were evaluated strictly at fixed baseline hyperparameters (`n_estimators=100`). Separate strict temporal tuning (`<=2015` and `<=2016`) confirms `ExtraTrees` generalizes stronger out-of-time when tuned fairly.
4. **Annual Macro-Climate Granularity:** `Annual_Rainfall` captures state-level yearly totals, omitting sowing-window timing, mid-season droughts, flowering heat stress, and unseasonal harvest rainfall.
5. **Absence of Direct Soil Properties in Training:** Neither soil N/P/K nor pH/organic carbon exist in the ML training table (`State` acts as a broad geographic proxy). Feature importance reflects statistical tree reliance (`Crop` + `State` + `Area` = `90.44%` MDI; `94.89%` Permutation $R^2$ drop), not agronomic causality.
6. **MAPE Threshold Exclusion:** `calculate_mape` excludes `y <= 0.05 t/ha` (`6` of `3,882` test rows), lowering Tuned RF MAPE from `36.69%` (unfiltered) to `33.76%` (`n = 3,876`).

---

## 2. Full-Stack System Limitations
1. **Heuristic Uncertainty Range:** `prediction_interval` in `prediction_service.py` uses `min(0.25 * ŷ, 1.28 * (rmse / 5.0))`, which is an uncalibrated heuristic range rather than a quantile or conformal prediction interval validated on heteroscedastic crop residuals.
2. **Static Financial & Advisory Lookups:** CACP MSP rates, wholesale benchmarks, fixed chemical unit costs (`14.5 INR/kg` fertilizer, `450 INR/kg` pesticide), PMFBY caps, KCC limits, Crop Doctor symptom rules, and Soil Health Card formulas are deterministic static helpers and must not be represented as live financial advice or computer-vision disease classification.
3. **Geographic Generalizability:** Training covers `30` Indian states/UTs (`54` non-coconut crops) from `1997–2020`; predictions outside India or post-2020 structural climate/cultivar shifts are out-of-distribution.

---

## 3. Concrete Future Research Directions
1. **Target Re-Audit & Harmonization:** Recompute state/district yields consistently as `Production / Area` where raw district tables are verified, and compare models across both targets.
2. **Symmetric Optimization Under Chronological Splits:** Run equal tuning budgets across `ExtraTrees`, `XGBoost`, `CatBoost`/`LightGBM`, and regularized `RandomForest` using rolling-origin or leave-last-years-out CV plus spatial `GroupKFold(groups=State)`.
3. **Quantile / Conformal Uncertainty Calibration:** Replace the heuristic margin formula with Random Forest quantile regression or split conformal prediction intervals calibrated per crop biomass tier.
4. **Sub-Seasonal Gridded Weather & Remote Sensing:** Align dekadal/monthly precipitation, temperature anomalies, and NDVI/NDWI satellite indicators with state-crop sowing calendars.
5. **Vision-Based Disease Inference:** Pair the existing Crop Doctor rule triage with an empirically benchmarked leaf disease CNN/ViT classifier rather than client-side image preview alone.
