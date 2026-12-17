# Complete Repository Research Audit Report

**Project Title:** AI-Based Crop Yield Prediction System Using Multi-Model Machine Learning Regression and Full-Stack Asynchronous Architecture  
**Audit Scope:** Full inspection of ML preprocessing, training, evaluation, XAI attribution, FastAPI backend, MongoDB persistence, React frontend, configuration files, automated tests, and existing documentation (`d:\AgriTech`).  
**Audit Environment:** Windows 11 (`AMD64 Family 25 Model 80 Stepping 0`), Python `3.13.4`, Scikit-Learn `1.8.0`, XGBoost `3.4.1`, NumPy `2.4.3`, Pandas `3.0.1`.

---

## 1. Project Architecture & Verified Technology Stack

The repository implements a decoupled three-tier web and ML application under an /api REST contract:

| Layer | Component | Verified Implementation / Versions | Source Evidence |
| :--- | :--- | :--- | :--- |
| **Frontend** | SPA & Bundler | React `^18.3.1`, React DOM `^18.3.1`, Vite `^5.2.11`, React Router DOM `^6.23.1`, Tailwind CSS `^3.4.4`, Recharts `^2.12.7`, Axios `^1.7.2`, Lucide React `^0.383.0` | [frontend/package.json](file:///d:/AgriTech/frontend/package.json) |
| **Frontend Tests** | Unit / Component Suite | Vitest `^2.1.9`, `@testing-library/react` `^16.3.3`, `jsdom` `^31.0.1` | [frontend/package.json](file:///d:/AgriTech/frontend/package.json), [frontend/src/test/](file:///d:/AgriTech/frontend/src/test) |
| **PWA Shell** | Offline Support | `manifest.webmanifest`, `sw.js`, `offline.html`, `192x192` & `512x512` PNG icons | [tests/test_security_and_config.py](file:///d:/AgriTech/tests/test_security_and_config.py#L79-L95) |
| **Backend** | ASGI Framework | FastAPI (`>=0.110.0`), Uvicorn (`>=0.28.0`), Pydantic v2 (`>=2.6.0`), HTTPX (`>=0.27.0`) | [backend/requirements.txt](file:///d:/AgriTech/backend/requirements.txt), [backend/app/main.py](file:///d:/AgriTech/backend/app/main.py) |
| **Security** | Auth & Hashing | PyJWT (`>=2.8.0`, `HS256`), direct `bcrypt` (`>=4.1.0`, 12 rounds) | [backend/app/auth/jwt_handler.py](file:///d:/AgriTech/backend/app/auth/jwt_handler.py), [backend/app/auth/security.py](file:///d:/AgriTech/backend/app/auth/security.py) |
| **Persistence** | Database & Driver | MongoDB (`mongo:8.0` in `docker-compose.yml`), Motor (`>=3.3.0`) AsyncIO driver, PyMongo (`>=4.6.0`) | [backend/app/database.py](file:///d:/AgriTech/backend/app/database.py), [docker-compose.yml](file:///d:/AgriTech/docker-compose.yml) |
| **ML Engine** | Training & Serving | Scikit-Learn `1.8.0`, XGBoost `3.4.1`, Pandas `3.0.1`, NumPy `2.4.3`, Joblib (`>=1.3.0`) | [ml/requirements.txt](file:///d:/AgriTech/ml/requirements.txt), [ml/training/train_and_evaluate.py](file:///d:/AgriTech/ml/training/train_and_evaluate.py) |
| **External API** | Meteorology | Open-Meteo Forecast API (`https://api.open-meteo.com/v1/forecast`) with deterministic IMD regional fallback | [backend/app/services/weather_service.py](file:///d:/AgriTech/backend/app/services/weather_service.py#L161-L295) |

---

## 2. Dataset Provenance, Dimensions & Preprocessing Audit

All checks below were independently executed against `ml/data/raw/crop_yield.csv` and `ml/data/processed/cleaned_crop_yield.csv` alongside [clean_data.py](file:///d:/AgriTech/ml/preprocessing/clean_data.py):

- **Upstream Raw Source:** Downloaded via `download_dataset()` in `ml/preprocessing/clean_data.py` from `https://raw.githubusercontent.com/Aswins10/Agricultural-Crop-Yield-in-Indian-States-Dataset/main/crop_yield.csv`, representing compiled DES-MoAFW state crop statistics and IMD rainfall (1997–2020, 24 unique years).
- **Raw Dimensions:** **19,689 rows × 10 columns** (`Crop`, `Crop_Year`, `Season`, `State`, `Area`, `Production`, `Annual_Rainfall`, `Fertilizer`, `Pesticide`, `Yield`), **0 missing values**, **0 exact duplicate rows**, **55 unique crops**, **30 unique states**, **6 unique seasons**.
- **Coconut Partitioning (`clean_data.py` lines 57–62):** **172 Coconut rows** (min `0.00`, median `8,466.32`, max `21,105.00` nuts/ha) are explicitly excluded (`df['Crop'] != 'Coconut'`), leaving **19,517 rows**.
- **Boundary Validation (`clean_data.py` lines 66–72):** Filtering `Area > 0` (0 dropped), `0 < Yield <= 250` (**105** rows with `Yield <= 0` dropped; **5** rows with `Yield > 250` dropped: Cashewnut TN 2008 `338.55`, Onion AP 2017 `381.42`, Maize MH 1997 `989.87`, Potato Delhi 2010 `311.02`, Potato Delhi 2011 `311.00`), and non-negative rainfall/fertilizer/pesticide (0 dropped) yields **19,407 processed rows × 13 columns**.
- **Processed Coverage:** **54 crops**, **30 states/UTs**, **6 seasons** (`Autumn`, `Kharif`, `Rabi`, `Summer`, `Whole Year`, `Winter`).
- **Feature Engineering (`clean_data.py` lines 76–85):** Creates `Fertilizer_per_Ha = Fertilizer / Area`, `Pesticide_per_Ha = Pesticide / Area` (both verified exact to 4 decimals: max rounding residual `0.000000`), and `Log_Area = np.log1p(Area)`.
- **CRITICAL FINDING — Upstream `Yield` vs `Production / Area` Discrepancy:** `clean_data.py` preserves the upstream `Yield` column verbatim rather than recomputing `Production / Area`. Independent verification found **7,093 / 19,407 rows (36.55%)** with `|Production / Area - Yield| > 0.1`, **1,288 rows (6.64%)** with `> 1.0`, and **6,209 rows (31.99%)** exceeding `10%` relative divergence (maximum absolute difference `220.2171` on `Onion, Andhra Pradesh, Kharif, 2018`, where `Production / Area = 27.3556` vs recorded `Yield = 247.5727`). Existing documentation (`docs/dataset.md`, `AboutPage.jsx`) erroneously states that `Yield` is calculated as `Production / Area` across all rows.

---

## 3. Machine Learning Methodology & Anti-Leakage Audit

Inspected in [ml/training/train_and_evaluate.py](file:///d:/AgriTech/ml/training/train_and_evaluate.py) and [train_model.py](file:///d:/AgriTech/train_model.py):

- **Actual Features Passed to Pipeline (`train_and_evaluate.py` lines 28–31):**
  - `CATEGORICAL_FEATURES = ['Crop', 'Season', 'State']`
  - `NUMERICAL_FEATURES = ['Area', 'Annual_Rainfall', 'Fertilizer_per_Ha', 'Pesticide_per_Ha', 'Crop_Year']`
  - Note: `Log_Area` is persisted in `cleaned_crop_yield.csv` for EDA (`ml/visualization/eda_generator.py`) but is **not** passed into the trained regression pipeline; `Crop_Year` **is** included.
- **Anti-Leakage Isolation (`build_preprocessor()`, lines 40–52):** `OneHotEncoder(handle_unknown='ignore', sparse_output=False)` and `StandardScaler()` are wrapped inside a `ColumnTransformer` chained inside a `Pipeline` and fitted solely on training partitions. **Zero preprocessing leakage** occurs across train-test or CV folds.
- **Train-Test Split & Cross-Validation:** Fixed `train_test_split(X, y, test_size=0.20, random_state=42)` creates **15,525 training** and **3,882 test** records identically for all 6 baselines (`LinearRegression`, `DecisionTreeRegressor`, `RandomForestRegressor`, `GradientBoostingRegressor`, `ExtraTreesRegressor`, `XGBRegressor`) and `RandomizedSearchCV`. `KFold(n_splits=5, shuffle=True, random_state=42)` runs strictly on `(X_train, y_train)`.
- **Hyperparameter Tuning (`lines 168–213`):** Only the highest-R² baseline (`RandomForestRegressor`) underwent `RandomizedSearchCV(n_iter=8, cv=3, scoring='r2', random_state=42)`. Optimal parameters saved in `crop_yield_model_v1.0.joblib` and `metadata.json`: `n_estimators=200`, `max_depth=None`, `min_samples_split=2`, `min_samples_leaf=1`.
- **MAPE Definition (`calculate_mape`, lines 33–38):** Filters `mask = y_true > 0.05` and divides by `sum(mask)` (`3,876` eligible rows; **`6` test rows excluded**). Unfiltered `mean_absolute_percentage_error` across all `3,882` rows yields `36.69%` instead of `33.76%` for the tuned Random Forest.
- **Feature Importance Method (`lines 243–267`):** Normalized Mean Decrease in Impurity (Gini/variance reduction) summed across one-hot dummy columns per categorical variable (`Crop 66.77%`, `State 14.83%`, `Area 8.84%`, `Annual_Rainfall 4.10%`, `Pesticide_per_Ha 1.61%`, `Crop_Year 1.58%`, `Fertilizer_per_Ha 1.25%`, `Season 1.00%`).

---

## 4. Reproducibility, Code Bugs & Backend/Frontend Audit

1. **Metadata CV Attribution Mismatch (`train_and_evaluate.py` lines 306–311):** `metadata.json` records `cross_validation: {cv_folds: 5, mean: 0.9044, std: 0.0334}`, copied from `comparison_df.iloc[0]` (the **untuned** baseline RF `max_depth=20, n_estimators=100`). Actual 5-fold CV of the tuned configuration (`max_depth=None, n_estimators=200`) is `0.9054 ± 0.0345`, while `RandomizedSearchCV` 3-fold `best_score_` was `0.9080`.
2. **Fallback `train_model.py` Divergence (`train_model.py` lines 40–56 vs `prediction_service.py` line 41):** If `crop_yield_model_v1.0.joblib` is absent at backend boot, `PredictionEngine.load_model()` triggers `train_model.py`, which trains an **untuned** `RandomForestRegressor(n_estimators=100, max_depth=20)` on **100%** of `cleaned_crop_yield.csv` (`19,407` rows) without updating `metadata.json`.
3. **Nested Windows Multiprocessing Contention (`train_and_evaluate.py` lines 118, 205):** Setting `n_jobs=-1` on both `RandomForestRegressor` and outer `cross_val_score` / `RandomizedSearchCV` triggers nested `loky` worker contention on Windows.
4. **Overfitting Under Unconstrained Depth:** Tuned RF achieves `Train R² = 0.9878` (`MAE = 0.2674 t/ha`) vs `Test R² = 0.8147` (`MAE = 0.8219 t/ha`). On chronological holdout (`Train <= 2016`, `Test 2017–2020`), tuned RF drops to `R² = 0.7868`, behind untuned `ExtraTreesRegressor` (`R² = 0.8284`) and baseline `RandomForestRegressor` (`R² = 0.8052`).
5. **Uncalibrated Heuristic Uncertainty Interval (`prediction_service.py` lines 101–106 & `PredictionResultPage.jsx` line 485):** Computes `margin = round(min(predicted_yield * 0.25, 1.28 * (rmse / 5.0)), 2)`. Dividing RMSE by an uncalibrated constant `5.0` and capping at `25%` does **not** constitute a statistically calibrated 80% prediction interval.
6. **Hardcoded Fallback KPIs (`admin.py` line 37, `analytics.py` line 210/220):** `admin.py` returns `4.9` average rating when `db.feedback` is empty; `analytics.py` defaults `most_predicted_crop` to `"Rice"` when `db.predictions` is empty.
7. **Inconsistent Clipping / Rounding:** `train_and_evaluate.py` clips predictions at `0.0`; `prediction_service.py` floors at `max(0.01, round(raw, 3))`; `simulation_service.py` floors at `max(0.01, round(raw, 2))`.
8. **Map Endpoint Repeated CSV I/O (`analytics.py` line 405):** `/api/map/states` reads CSV from disk on every request instead of using cached `_load_processed_df()`.
9. **Static Economic / Agronomy Lookups (`simulation_service.py`, `crop_doctor_service.py`, `farmingAdvisory.js`):** CACP 2024–25 MSP table, wholesale horticulture references, fixed input prices (`14.5 INR/kg` fertilizer, `450.0 INR/kg` pesticide), PMFBY statutory caps (`2.0%` / `1.5%` / `5.0%`), KCC norms, Crop Doctor ICAR-aligned rules, and Soil Health Card formulas are deterministic static engineering calculators, **not** live bank/mandi feeds or statistically validated financial/insurance advice.

---

## 5. Documentation & UI Contradictions Found

| Artifact | Documented Claim | Actual Verified State in Code |
| :--- | :--- | :--- |
| `PROJECT_PLAN.md` | React 19, React Router v7, `/api/v1`, Stratified split, `GridSearchCV`, `R² = 0.935`, `MAE = 0.48`, `MAPE = 14.2%`, `role: "USER"`, `crop_yield_model_v1.joblib` | React `18.3.1`, React Router `6.23.1`, `/api`, non-stratified split, `RandomizedSearchCV`, `R² = 0.8147`, `MAE = 0.8219`, `MAPE = 33.76%`, `role: "FARMER" \| "ADMIN"`, `crop_yield_model_v1.0.joblib` |
| `docs/model-evaluation.md` | Lists `crop_yield_model_v1.joblib`; formula omits `y_i > 0.05` threshold exclusion used in `calculate_mape`; does not distinguish baseline vs tuned CV | Saved as `crop_yield_model_v1.0.joblib`; `calculate_mape` excludes `6` test samples `<= 0.05` (`3,876 / 3,882`) |
| `docs/ml-pipeline.md` | Lists `crop_yield_model_v1.joblib` and `< 15ms` cold-start latency claim (unverified benchmark) | Artifact is `crop_yield_model_v1.0.joblib`; latency not formally benchmarked |
| `docs/dataset.md` | States `Yield` is `"calculated as Production / Area"` | Upstream `Yield` column preserved as-is; differs from `Production / Area` by `> 0.1` in `7,093` rows |
| `docs/api.md`, `docs/architecture.md`, `docs/database.md` | `/api/v1`, `"role": "USER"`, omits `/recommend-crops`, `/crop-doctor/*`, `/weather/*`, `/simulate`, `/map/states`, `DELETE /predictions/{id}`, `/admin/feedback` | Mounted under `/api`, roles `FARMER`/`ADMIN`, all 22+ live routes active in `routes/` |
| `TESTING.md` | Lists only 4 ML tests and 7 API tests | Repository contains 25 pytest tests + frontend Vitest suite + production `vite build` |
| `PredictionResultPage.jsx` | Displays `"Estimated 80% Empirical Interval"` | Underlying formula (`min(0.25*y, 1.28*(rmse/5))`) is an uncalibrated heuristic range |
| `AboutPage.jsx` | Says `>50%` Indian workforce, `Yield = Production / Area`, and cites `0.9044 ± 0.0334` without noting baseline vs tuned | Baseline RF 5-fold CV is `0.9044 ± 0.0334`; Tuned RF 5-fold CV is `0.9054 ± 0.0345` |
