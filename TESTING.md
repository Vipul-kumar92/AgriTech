# Automated & Manual Testing Strategy

## 1. Automated Test Execution

### A. Machine Learning, Security & Audit Unit Tests (No Live MongoDB Required)
Verifies artifact integrity, metadata schema, dataset consistency, multi-crop inference, MAPE eligibility math, empty-DB KPI guards, and OAuth/PWA hardening.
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

---

## 2. Manual Verification Workflow

1. **Start Services**:
   - Backend: `python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000`
   - Frontend: `cd frontend && npm run dev`
2. **Access Web Application**: Open `http://localhost:5173` in any modern web browser.
3. **Login**: Click **Sign In**, then use the development **Demo Farmer** quick-fill button (configured via `backend/app/database.py`) or register a new account.
4. **Make Prediction**: Navigate to `/predict`, select crop (e.g. Wheat), state (Punjab), season (Rabi), and farm parameters. Click **Generate Prediction**.
5. **Inspect Breakdown**: Verify predicted yield in **tonnes/hectare**, total production in **tonnes**, indicative heuristic uncertainty range, and feature influence.
6. **Submit Feedback**: Provide rating and qualitative remarks.
7. **Audit & Analytics**: Explore `/history`, `/analytics`, `/dataset-insights`, and `/model-performance`.
8. **Admin Center**: Sign in with an `ADMIN` account to access `/admin`, `/admin/users`, and `/admin/predictions`.
