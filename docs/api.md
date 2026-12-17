# REST API Documentation & Endpoint Specification

Base URL: `http://localhost:8000/api`

Interactive Swagger OpenAPI UI available at: `http://localhost:8000/docs`

---

## 1. Authentication Endpoints

### `POST /api/auth/register`
Register a new user account.
* **Request Body**:
  ```json
  {
    "name": "Ramesh Patel",
    "email": "ramesh@example.com",
    "password": "Password@123"
  }
  ```
* **Response (201 Created)**:
  ```json
  {
    "access_token": "eyJhbGciOi...",
    "token_type": "bearer",
    "user": {
      "id": "67401a...",
      "name": "Ramesh Patel",
      "email": "ramesh@example.com",
      "role": "FARMER",
      "created_at": "2026-09-21T10:00:00Z"
    }
  }
  ```

### `POST /api/auth/login`
Authenticate existing account and retrieve JWT bearer token.
* **Request Body**:
  ```json
  {
    "email": "user@example.com",
    "password": "<password>"
  }
  ```
* **Response (200 OK)**: Returns JWT bearer token and user object.

### `GET /api/auth/me` & `PUT /api/auth/profile`
Retrieve or update profile details (`name`, `phone`, `picture`) for the authenticated user.
* **Headers**: `Authorization: Bearer <token>`

---

## 2. Crop Yield Prediction Endpoints

### `POST /api/predict`
Run real machine learning inference for crop yield estimation.
* **Request Body**:
  ```json
  {
    "crop": "Rice",
    "season": "Kharif",
    "state": "Punjab",
    "area": 120.0,
    "annual_rainfall": 1150.0,
    "fertilizer": 18000.0,
    "pesticide": 420.0,
    "crop_year": 2024
  }
  ```
* **Response (200 OK)**:
  ```json
  {
    "prediction_id": "67402f...",
    "predicted_yield": 4.15,
    "unit": "tonnes/hectare",
    "predicted_total_production": 498.0,
    "production_unit": "metric tonnes",
    "prediction_interval": {
      "lower": 3.35,
      "upper": 4.95
    },
    "model_version": "v1.0",
    "model_name": "Random Forest Regressor (Optimized)",
    "created_at": "2026-09-21T10:05:00Z",
    "input_summary": { ... },
    "feature_influence": {
      "Crop": 66.77,
      "State": 14.83,
      "Area": 8.84,
      "Annual_Rainfall": 4.10,
      "Pesticide_per_Ha": 1.61,
      "Crop_Year": 1.58,
      "Fertilizer_per_Ha": 1.25,
      "Season": 1.00
    }
  }
  ```

### `GET /api/predictions`
Retrieve user's historical prediction logs with pagination and filters (`crop`, `state`, `season`, `search`).

### `GET /api/predictions/{prediction_id}` & `DELETE /api/predictions/{prediction_id}`
Retrieve granular details or delete a prediction owned by the authenticated user (or any prediction for `ADMIN`).

---

## 3. Analytics, Advisory, Weather & Admin Endpoints

- `GET /api/analytics` — KPIs, crop/state/season distributions, rainfall & fertilizer trends, and 24-year yearly trajectory.
- `GET /api/dataset/stats` — Statistical provenance and unique categories (`54` crops, `30` states, `6` seasons) of the `19,407`-record dataset.
- `GET /api/models` & `GET /api/models/{version}` — Benchmarks of all 6 evaluated baseline regressors plus active model metadata.
- `GET /api/feature-importance` — Normalized MDI feature influence percentages (non-causal).
- `POST /api/recommend-crops` — Vectorized Top-$N$ crop ranking by estimated net MSP return (`Best Profit` vs `Best Yield`).
- `GET /api/economics/msp` — Indicative MSP vs custom Mandi revenue, static PMFBY caps, and KCC limit estimates.
- `POST /api/simulate` — Rainfall shock (`-40%..+40%`) and fertilizer rate (`50..250 kg/ha`) sensitivity simulation.
- `GET /api/weather/live` & `GET /api/weather/locate` — Open-Meteo 7-day forecast (with IMD fallback) and Haversine GPS nearest-state resolver.
- `GET /api/crop-doctor/catalog` & `POST /api/crop-doctor/diagnose` — Rule-based pest/disease/nutrient triage linked to 3-day spray windows.
- `GET /api/map/states` — Regional yield tiers across all 30 states/UTs.
- `POST /api/feedback` — Submit 1–5 star ratings and comments for a prediction.
- `GET /api/admin/stats`, `GET /api/admin/users`, `PUT /api/admin/users/{id}/role`, `GET /api/admin/predictions`, `GET /api/admin/logs`, `GET /api/admin/feedback` — Admin governance endpoints (`role: ADMIN`).
- `GET /api/health` — Liveness and readiness check verifying MongoDB and ML pipeline status.
