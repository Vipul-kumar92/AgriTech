# Automated & Manual Testing Strategy

## 1. Automated Test Execution

### A. Machine Learning, Security & Audit Unit Tests (No Live MongoDB Required)
Verifies artifact integrity, metadata schema, dataset consistency, multi-crop inference, MAPE boundary math (`0.0`, `0.05`, all-excluded), unavailable feature-importance guards, strict `select_tuning_spec()` matching, isolated `train_quick()` emergency bootstrap, strict chronological isolation, empty-DB KPI guards, and OAuth/PWA hardening.
```bash
python -m pytest tests/test_ml_pipeline.py tests/test_security_and_config.py tests/test_audit_fixes.py -v
```

### B. FastAPI Backend Integration Tests (Requires Live MongoDB at `MONGODB_URL`)
Tests server health, JWT authentication, user registration, valid/invalid prediction payloads, Crop Doctor, Top-5 recommender, MSP/PMFBY/KCC economics, and admin endpoints.
```bash
python -m pytest backend/tests/test_api.py -v
```
*(Note: `backend/tests/test_api.py` requires an active MongoDB server and will fail with `ServerSelectionTimeoutError` inside offline/sandboxed shells without MongoDB.)*

### C. Frontend Vitest Suite & Production Build Verification
```bash
cd frontend
npm test
npm run build
```

### D. Latest Executed Test Outcomes (`2026-12-17`)

| Suite | Command | Environment | Date | Outcome & Timing |
| :--- | :--- | :--- | :--- | :--- |
| **ML, Security & Audit Unit Suite** | `python -m pytest tests/test_ml_pipeline.py tests/test_security_and_config.py tests/test_audit_fixes.py -v` | Sandboxed (`BypassSandbox=false`) | `2026-12-17` | **18 passed, 0 failed** (`44.01s`) |
| **FastAPI Integration Suite (Offline Sandbox)** | `python -m pytest backend/tests/test_api.py -v` | Offline sandbox (`BypassSandbox=false`, MongoDB blocked) | `2026-12-17` | **0 passed, 16 failed — Timed out (`ServerSelectionTimeoutError`, `65.79s`)** *(not passing)* |
| **FastAPI + MongoDB Integration Suite (Host DB)** | `python -m pytest backend/tests/test_api.py -v` | Host MongoDB (`BypassSandbox=true`) | `2026-12-17` | **16 passed, 0 failed** (`10.61s`) |
| **Frontend Vitest Unit Suite** | `cd frontend; npm test` (`vitest run`) | Sandboxed (`BypassSandbox=false`) | `2026-12-17` | **3 files / 7 tests passed** (`5.56s`) |
| **Frontend Production Build** | `cd frontend; npm run build` (`vite build`) | Sandboxed (`BypassSandbox=false`) | `2026-12-17` | **Passed** (`2,391` modules transformed, `11.89s`) |

Verbatim pytest summaries preserved from `2026-12-17` terminal logs:
```text
# Offline sandbox unit/security/audit run:
======================= 18 passed, 2 warnings in 44.01s =======================

# Offline sandbox backend integration run (MongoDB unreachable):
E pymongo.errors.ServerSelectionTimeoutError: localhost:27017: timed out (Timeout: 3.0s)
================== 16 failed, 2 warnings in 65.79s (0:01:05) ==================

# Host MongoDB backend integration run (separate execution outside offline sandbox):
======================= 16 passed, 2 warnings in 10.61s =======================
```

---

## 2. Manual Verification Workflow

1. **Start Services**:
   - Backend: `python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000`
   - Frontend: `cd frontend && npm run dev`
2. **Access Web Application**: Open `http://localhost:5173` in any modern web browser.
3. **Login**: Click **Sign In**, then register a new account or sign in using your configured local development account (`backend/app/database.py` seeds development identities; passwords are omitted from documentation).
4. **Make Prediction**: Navigate to `/predict`, select crop (e.g. Wheat), state (Punjab), season (Rabi), and farm parameters. Click **Generate Prediction**.
5. **Inspect Breakdown**: Verify predicted yield in **tonnes/hectare**, total production in **tonnes**, **Indicative Heuristic Uncertainty Range (uncalibrated)**, and feature influence.
6. **Submit Feedback**: Provide rating and qualitative remarks.
7. **Audit & Analytics**: Explore `/history`, `/analytics`, `/dataset-insights`, and `/model-performance`.
8. **Admin Center**: Sign in with an `ADMIN` account to access `/admin`, `/admin/users`, and `/admin/predictions`.
