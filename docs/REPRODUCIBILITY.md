# Reproducibility Guide

## 1. Verified Runtime Environment
All benchmark experiments were reproduced on:
- **OS & CPU:** Windows 11 (`AMD64 Family 25 Model 80 Stepping 0`)
- **Python:** `3.13.4`
- **ML Packages:** `scikit-learn==1.8.0`, `xgboost==3.4.1`, `numpy==2.4.3`, `pandas==3.0.1`, `joblib==1.5.3` (`ml/requirements.txt`)
- **Dataset SHA-256 Checksums (`2026-12-17T14:12:15`):**
  - `ml/data/raw/crop_yield.csv`: `ab9bc356b1f8107d490376cec24450a0e2906322ad25788ab22fb32537ab1f8f`
  - `ml/data/processed/cleaned_crop_yield.csv`: `a5f2180b947bbe4dec0e2c6187e45f1ad6b03e495b8f484415ca992f0c8578df`
- **Archived Historical Artifacts:** Preserved at `ml/models/archive/metadata_2026-09-21_v1.0.json`, `ml/models/archive/model_comparison_2026-09-21.csv`, and `ml/models/archive/chronological_validation_exploratory_2026-12-17.json`.
- **Frontend Node Packages:** `react@^18.3.1`, `react-dom@^18.3.1`, `react-router-dom@^6.23.1`, `vite@^5.2.11`, `vitest@^2.1.9` (`frontend/package.json`)

---

## 2. Deterministic Seeds & Commands

| Step | Command | Fixed Seeds | Output Artifacts |
| :--- | :--- | :--- | :--- |
| **1. Preprocess Data** | `python ml/preprocessing/clean_data.py` | Deterministic filter | `ml/data/processed/cleaned_crop_yield.csv`, `docs/dataset.md` |
| **2. Train & Evaluate Full Suite** | `python ml/training/train_and_evaluate.py` | `random_state=42` (`split`, `KFold`, estimators, `RandomizedSearchCV`) | `ml/models/crop_yield_model_v1.0.joblib`, `ml/models/metadata.json`, `ml/models/model_comparison.csv`, `ml/models/chronological_validation.json`, `docs/experiments.md`, `docs/model-evaluation.md`, `docs/ml-pipeline.md` |
| **3. Verify ML, Security & Audit Suites** | `python -m pytest tests/test_ml_pipeline.py tests/test_security_and_config.py tests/test_audit_fixes.py -v` | N/A | ML, MAPE, feature-importance guard, tuning-dispatch, emergency-bootstrap, chronological-split & security assertions without live MongoDB |
| **4. Verify API Suite (requires MongoDB)** | `python -m pytest backend/tests/test_api.py -v` | N/A | Requires reachable MongoDB instance (`MONGODB_URL`) |
| **5. Verify Frontend Tests & Build** | `cd frontend && npm test && npm run build` | N/A | Vitest unit tests + production bundle in `frontend/dist/` |

---

## 3. Known Reproducibility Traps & Mitigations

1. **`train_model.py` Emergency Bootstrap Isolation:**
   - Running `python train_model.py` (or letting `PredictionEngine.load_model()` invoke it when `crop_yield_model_v1.0.joblib` is missing) now writes strictly to isolated files (`ml/models/crop_yield_model_emergency.joblib` and `ml/models/metadata_emergency.json`) flagged with `"is_emergency_bootstrap": true`, `"holdout_metrics_available": false`, `"metrics": null`, and `"cross_validation": null`. It never overwrites `crop_yield_model_v1.0.joblib` or `metadata.json`, and `/api/analytics`, `/api/health`, and `/api/predict` suppress unverified R² claims when serving emergency bootstrap predictions.
2. **Windows Nested Multiprocessing (`n_jobs=-1`):**
   - Setting `n_jobs=-1` on both an ensemble estimator and outer `cross_val_score` / `RandomizedSearchCV` causes heavy `loky` worker contention on Windows 11. Using `n_jobs=1` in the outer CV/search wrapper while keeping `n_jobs=-1` inside individual tree estimators executes deterministically without worker stalls.
3. **Unpinned Dependency Lower Bounds:**
   - `ml/requirements.txt` and `backend/requirements.txt` specify `>=` lower bounds (`scikit-learn>=1.4.0`, `xgboost>=2.0.0`). Future major upgrades can shift split tie-breaking or serialization compatibility (`joblib` pickles across major `scikit-learn` versions); pin exact tested versions in lock/audit records when archiving experiments.
4. **Live MongoDB & Network Dependency in Tests:**
   - `backend/tests/test_api.py` requires a running MongoDB server (`localhost:27017` by default) and `fetch_live_weather()` makes an external HTTPS call to Open-Meteo (falling back deterministically to IMD regional benchmarks when offline or in sandboxed environments).
