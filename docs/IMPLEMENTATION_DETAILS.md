# Full-Stack Implementation Details

## 1. Backend Architecture (`backend/app/`)
- **Entrypoint (`main.py`):** FastAPI ASGI app mounting 7 routers (`auth`, `predict`, `analytics`, `models_info`, `feedback`, `admin`, `crop_doctor`) plus `/api/health` under `/api` (not `/api/v1`). On startup, `lifespan()` connects Motor to MongoDB and preloads `PredictionEngine.get_instance()`.
- **Inference Service (`services/prediction_service.py`):**
  - `PredictionEngine` loads `ml/models/crop_yield_model_v1.0.joblib` and `ml/models/metadata.json`.
  - Derives `Fertilizer_per_Ha = fertilizer / area` and `Pesticide_per_Ha = pesticide / area` server-side from Pydantic-validated `PredictionInput` (`area > 0`, `annual_rainfall >= 0`, `fertilizer >= 0`, `pesticide >= 0`, `1990 <= crop_year <= 2035`).
  - Clamps predicted yield via `max(0.01, round(raw_prediction, 3))` (`tonnes/hectare`) and computes `total_production = round(predicted_yield * area, 2)`.
  - Computes a **non-calibrated heuristic uncertainty band** (`margin = round(min(predicted_yield * 0.25, 1.28 * (rmse / 5.0)), 2)`), exposed in `prediction_interval` (`lower`, `upper`). This heuristic must not be presented as a statistically calibrated confidence/prediction interval.
  - Persists inference records to MongoDB `predictions` and `system_logs`.
- **Agronomic Simulation & Farm Economics (`services/simulation_service.py`):**
  - `recommend_top_crops()` (`/api/recommend-crops`): Filters historical regional crops in `(State, Season)` from `cleaned_crop_yield.csv`, runs one vectorized `pipeline.predict(batch_df)` call, and ranks top-$N$ crops by estimated net return (`gross_revenue - chemical_cost`).
  - `run_what_if_simulation()` (`/api/simulate`): Sweeps 9 rainfall perturbations (`-40%` to `+40%`) and 9 fertilizer rates (`50` to `250 kg/ha`).
  - `calculate_farm_economics()` & `calculate_pmfby_and_kcc()` (`/api/economics/msp`): Uses static lookup dictionaries (`MSP_RATES_INR_PER_QUINTAL` mixing CACP 2024–25 MSP gazette values with static wholesale market benchmarks, fixed fertilizer `14.5 INR/kg` and pesticide `450.0 INR/kg` costs, static `SCALE_OF_FINANCE_PER_HA_INR` defaulting to `50,000 INR/ha`, statutory PMFBY farmer caps of `2.0%` Kharif / `1.5%` Rabi / `5.0%` commercial, and KCC `1.10x` sum insured estimate). These outputs are educational estimates, not live bank/mandi quotes or validated financial/insurance advice.
- **Meteorology & GPS Lookup (`services/weather_service.py`):**
  - Stores centroid latitude/longitude and IMD annual rainfall benchmarks for `30` Indian states/UTs (`STATE_COORDINATES`).
  - `resolve_nearest_state()` (`/api/weather/locate`) uses Haversine distance (`_haversine_km`).
  - `fetch_live_weather()` (`/api/weather/live`) requests 7-day daily + current telemetry from Open-Meteo (`forecast_days=7`), falling back deterministically to IMD historical climatology if unreachable, and builds bilingual 3-day spray/irrigation warnings (`DELAY_SPRAY`, `CAUTION`, `IRRIGATION_ALERT`, `SAFE`).
- **Crop Doctor Triage (`services/crop_doctor_service.py`, `routes/crop_doctor.py`):**
  - Rule-based symptom catalog (`10` symptoms across nutrient, fungal, pest, root/soil classes) with crop-specific diagnostic refinements, area-scaled bio-control/chemical suggestions, and 3-day spray window status via `fetch_live_weather()`. Does **not** run computer-vision inference on uploaded leaf images (leaf upload in UI is a client-side visual preview only).
- **Security & RBAC (`auth/`, `routes/auth.py`, `routes/admin.py`, `database.py`):**
  - Passwords hashed with direct `bcrypt` (`12` rounds). Signed `HS256` JWT tokens (`ACCESS_TOKEN_EXPIRE_MINUTES = 1440`).
  - `POST /api/auth/register` standardizes new accounts to `FARMER`.
  - `POST /api/auth/google` verifies tokens against Google `tokeninfo` when `ALLOW_DEV_OAUTH_BYPASS=False` (production default), while allowing dev bypass when `ALLOW_DEV_OAUTH_BYPASS=True`.
  - Admin endpoints (`/api/admin/stats`, `/users`, `/users/{id}/role`, `/predictions`, `/logs`, `/feedback`) enforce `get_current_admin` (`role == "ADMIN"`).

---

## 2. Frontend Client (`frontend/src/`)
- **Framework:** React `18.3.1`, Vite `5.2.11`, Tailwind CSS `3.4.4`, React Router `6.23.1`, Recharts `2.12.7`, Axios `1.7.2` (`/api` base URL with JWT request interceptor & 401 redirect).
- **Lazy-Loaded Route Set (`App.jsx`):** Public exploration pages (`/`, `/about`, `/dataset-insights`, `/model-performance`, `/feature-importance`, `/analytics`, `/map`, `/simulator`, `/crop-doctor`, `/predict`, `/predict/result/:id`), farmer authenticated routes (`/dashboard`, `/history`, `/profile`), and admin routes (`/admin`, `/admin/users`, `/admin/predictions`).
- **Client Utilities (`src/utils/`):**
  - `farmingAdvisory.js`: Rule-based Urea/DAP/MOP basal vs. top-dressing splits and interactive Soil Health Card (`N, P, K, pH, Organic Carbon`) bag + Lime/Gypsum calculators (`vitest`-tested).
  - `voiceParser.js`: Bilingual English/Hindi voice transcript parser supporting unit conversion (`acre -> hectare`) (`vitest`-tested).
  - `Navbar.test.jsx`: Verifies role-aware brand logo routing and Crop Doctor navigation (`vitest`-tested).
