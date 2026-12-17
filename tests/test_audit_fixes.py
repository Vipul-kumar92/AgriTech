"""
Unit & Mock-Integration Tests for Audit Fixes & Metric Consistency
Verifies MAPE threshold filtering, heuristic interval labeling, empty-DB KPI fallbacks,
cached map aggregation, and negative-input resilience without requiring live MongoDB.
"""

import json
from unittest.mock import AsyncMock, MagicMock, patch
import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient
from sklearn.linear_model import LinearRegression
from sklearn.pipeline import Pipeline

from backend.app.auth.jwt_handler import create_access_token
from backend.app.main import app
from backend.app.services.prediction_service import PredictionEngine
from backend.app.services.simulation_service import calculate_farm_economics
from ml.training.train_and_evaluate import (
    ALL_FEATURES,
    build_preprocessor,
    calculate_mape,
    compute_feature_importance,
    run_chronological_validation,
    select_tuning_spec,
)
from train_model import train_quick


def test_calculate_mape_uses_eligible_denominator():
    """Verify calculate_mape excludes y_true <= 0.05 and divides by eligible count."""
    y_true = np.array([0.01, 0.05, 10.0, 20.0])
    y_pred = np.array([1.0, 1.0, 12.0, 18.0])
    # Eligible rows: 10.0 (20% error) and 20.0 (10% error) -> mean = 15.0%
    assert calculate_mape(y_true, y_pred) == pytest.approx(15.0)


def test_farm_economics_clamps_negative_inputs():
    """Verify static MSP/PMFBY helper safely guards negative input arguments."""
    econ = calculate_farm_economics(
        crop="Wheat",
        area_ha=-5.0,
        predicted_yield_t_ha=-2.0,
        fertilizer_kg=-100.0,
        pesticide_kg=-10.0,
        season="Rabi",
    )
    assert econ["area_hectares"] == 0.01
    assert econ["predicted_yield_t_ha"] == 0.0
    assert econ["gross_revenue_inr"] == 0.0
    assert econ["total_chemical_cost_inr"] == 0.0
    assert econ["pmfby_insurance"]["farmer_premium_pct"] == 1.5


def test_empty_db_kpi_fallbacks_are_honest():
    """Verify /api/admin/stats and /api/analytics do not return fabricated defaults on empty DB."""
    admin_token = create_access_token({"sub": "admin@agritech.com", "role": "ADMIN"})

    empty_cursor = MagicMock()
    empty_cursor.to_list = AsyncMock(return_value=[])

    mock_db = MagicMock()
    mock_db.users.count_documents = AsyncMock(return_value=1)
    mock_db.users.find_one = AsyncMock(
        return_value={"_id": "a1", "email": "admin@agritech.com", "role": "ADMIN", "name": "Admin"}
    )
    mock_db.predictions.count_documents = AsyncMock(return_value=0)
    mock_db.predictions.aggregate = MagicMock(return_value=empty_cursor)
    mock_db.feedback.count_documents = AsyncMock(return_value=0)
    mock_db.feedback.aggregate = MagicMock(return_value=empty_cursor)
    mock_db.system_logs.count_documents = AsyncMock(return_value=0)

    with (
        patch("backend.app.main.connect_to_mongo", AsyncMock()),
        patch("backend.app.main.close_mongo_connection", AsyncMock()),
        patch("backend.app.auth.jwt_handler.get_database", return_value=mock_db),
        patch("backend.app.routes.admin.get_database", return_value=mock_db),
        patch("backend.app.routes.analytics.get_database", return_value=mock_db),
    ):
        with TestClient(app) as tc:
            admin_res = tc.get("/api/admin/stats", headers={"Authorization": f"Bearer {admin_token}"})
            assert admin_res.status_code == 200
            assert admin_res.json()["average_feedback_rating"] == 0.0

            analytics_res = tc.get("/api/analytics")
            assert analytics_res.status_code == 200
            assert analytics_res.json()["kpi"]["most_predicted_crop"] == "N/A"


def test_predict_endpoint_exposes_heuristic_uncertainty_label():
    """Verify /api/predict returns non-calibrated heuristic uncertainty metadata and positive bounds."""
    inserted_res = MagicMock()
    inserted_res.inserted_id = "67402f000000000000000001"

    mock_db = MagicMock()
    mock_db.predictions.insert_one = AsyncMock(return_value=inserted_res)
    mock_db.system_logs.insert_one = AsyncMock()

    with (
        patch("backend.app.main.connect_to_mongo", AsyncMock()),
        patch("backend.app.main.close_mongo_connection", AsyncMock()),
        patch("backend.app.services.prediction_service.get_database", return_value=mock_db),
    ):
        with TestClient(app) as tc:
            res = tc.post(
                "/api/predict",
                json={
                    "crop": "Rice",
                    "season": "Kharif",
                    "state": "Punjab",
                    "area": 25.0,
                    "annual_rainfall": 650.0,
                    "fertilizer": 3500.0,
                    "pesticide": 65.0,
                    "crop_year": 2024,
                },
            )
            assert res.status_code == 200
            body = res.json()
            assert body["interval_methodology"] == "heuristic_uncalibrated"
            assert body["predicted_yield"] >= 0.01
            assert body["prediction_interval"]["lower"] >= 0.01
            assert body["prediction_interval"]["upper"] >= body["predicted_yield"]

            map_res = tc.get("/api/map/states")
            assert map_res.status_code == 200
            assert len(map_res.json()) == 30


def test_calculate_mape_zero_near_zero_and_all_excluded():
    """Verify MAPE safely handles zeros, near-zero threshold boundary, and empty eligible sets."""
    assert calculate_mape([0.0, 10.0], [1.5, 11.0]) == pytest.approx(10.0)
    assert calculate_mape([0.05, 0.0501, 10.0], [0.5, 0.0501, 12.0]) == pytest.approx(10.0)
    assert calculate_mape([0.0, 0.01, 0.05], [1.0, 2.0, 3.0]) == 0.0


def test_feature_importance_unavailable_without_hardcoded_fallback(tmp_path):
    """Ensure non-tree estimators and empty metadata return unavailable instead of fake percentages."""
    sample_df = pd.DataFrame({
        "Crop": ["Rice", "Wheat", "Maize", "Rice"],
        "Season": ["Kharif", "Rabi", "Kharif", "Rabi"],
        "State": ["Punjab", "Haryana", "Bihar", "Punjab"],
        "Area": [100.0, 200.0, 150.0, 120.0],
        "Annual_Rainfall": [700.0, 500.0, 900.0, 650.0],
        "Fertilizer_per_Ha": [100.0, 120.0, 80.0, 110.0],
        "Pesticide_per_Ha": [1.0, 1.5, 0.8, 1.2],
        "Crop_Year": [2015, 2016, 2017, 2018],
    })
    y = np.array([3.5, 4.1, 2.8, 3.7])
    pipe = Pipeline([("preprocessor", build_preprocessor()), ("regressor", LinearRegression())])
    pipe.fit(sample_df[ALL_FEATURES], y)

    report = compute_feature_importance(pipe)
    assert report["available"] is False
    assert report["importances"] is None

    empty_meta = tmp_path / "metadata.json"
    empty_meta.write_text(json.dumps({"model_name": "Linear Regression", "feature_importance_percent": None}), encoding="utf-8")

    with (
        patch("backend.app.main.connect_to_mongo", AsyncMock()),
        patch("backend.app.main.close_mongo_connection", AsyncMock()),
        patch("backend.app.routes.analytics.settings.METADATA_PATH", str(empty_meta)),
    ):
        with TestClient(app) as tc:
            res = tc.get("/api/feature-importance")
            assert res.status_code == 200
            data = res.json()
            assert data["available"] is False
            assert data["features"] == []


def test_select_tuning_spec_matches_candidate_strictly():
    """Ensure tuning dispatch never substitutes XGBRegressor for unsupported model names."""
    assert select_tuning_spec("Linear Regression") is None
    assert select_tuning_spec("Decision Tree Regressor") is None
    assert select_tuning_spec("Gradient Boosting Regressor") is None

    rf_spec = select_tuning_spec("Random Forest Regressor")
    et_spec = select_tuning_spec("Extra Trees Regressor")
    xgb_spec = select_tuning_spec("XGBoost Regressor")
    assert rf_spec is not None and type(rf_spec[0]).__name__ == "RandomForestRegressor"
    assert et_spec is not None and type(et_spec[0]).__name__ == "ExtraTreesRegressor"
    assert xgb_spec is not None and type(xgb_spec[0]).__name__ == "XGBRegressor"


def test_emergency_bootstrap_isolated_from_holdout_metrics(tmp_path):
    """Verify emergency bootstrap writes isolated artifacts with holdout_metrics_available=False."""
    mini_csv = tmp_path / "mini_yield.csv"
    pd.DataFrame({
        "Crop": ["Rice", "Wheat", "Maize", "Rice", "Wheat", "Maize"],
        "Season": ["Kharif", "Rabi", "Kharif", "Kharif", "Rabi", "Kharif"],
        "State": ["Punjab", "Haryana", "Bihar", "Punjab", "Haryana", "Bihar"],
        "Area": [100.0, 200.0, 150.0, 120.0, 180.0, 140.0],
        "Annual_Rainfall": [700.0, 500.0, 900.0, 650.0, 520.0, 880.0],
        "Fertilizer_per_Ha": [100.0, 120.0, 80.0, 110.0, 125.0, 85.0],
        "Pesticide_per_Ha": [1.0, 1.5, 0.8, 1.2, 1.4, 0.9],
        "Crop_Year": [2014, 2015, 2016, 2017, 2018, 2019],
        "Yield": [3.5, 4.1, 2.8, 3.7, 4.2, 2.9],
    }).to_csv(mini_csv, index=False)

    emerg_model = tmp_path / "crop_yield_model_emergency.joblib"
    emerg_meta = tmp_path / "metadata_emergency.json"
    meta = train_quick(data_path=str(mini_csv), model_path=str(emerg_model), metadata_path=str(emerg_meta))
    assert emerg_model.exists()
    assert emerg_meta.exists()
    assert meta["is_emergency_bootstrap"] is True
    assert meta["holdout_metrics_available"] is False
    assert meta["metrics"] is None
    assert meta["cross_validation"] is None

    engine = PredictionEngine()
    with (
        patch("backend.app.services.prediction_service.settings.MODEL_PATH", str(tmp_path / "missing_v1.joblib")),
        patch("backend.app.services.prediction_service.settings.METADATA_PATH", str(tmp_path / "missing_meta.json")),
    ):
        engine.load_model()
        assert engine.is_emergency_bootstrap is True
        assert "rmse" not in (engine.metadata.get("metrics") or {})


def test_chronological_validation_enforces_temporal_cutoff():
    """Verify chronological split separates <= cutoff_year training from > cutoff_year test."""
    rows = []
    for yr in range(2012, 2020):
        rows.append({
            "Crop": "Rice" if yr % 2 == 0 else "Wheat",
            "Season": "Kharif" if yr % 2 == 0 else "Rabi",
            "State": "Punjab",
            "Area": 100.0 + yr,
            "Annual_Rainfall": 700.0 + (yr - 2012) * 10.0,
            "Fertilizer_per_Ha": 110.0,
            "Pesticide_per_Ha": 1.2,
            "Crop_Year": yr,
            "Yield": 3.2 + (yr - 2012) * 0.1,
        })
    df = pd.DataFrame(rows)
    res = run_chronological_validation(df, cutoff_year=2016, random_state=42, run_temporal_tuning=False)
    assert res is not None
    assert res["cutoff_year"] == 2016
    assert res["train_years"] == "2012-2016"
    assert res["test_years"] == "2017-2019"
    assert res["train_records"] == 5
    assert res["test_records"] == 3
    assert len(res["baseline_results"]) == 7
    assert all("d=None, n=200" not in r["model"] for r in res["results"])
    assert "RandomizedSearchCV fit solely on Crop_Year <= 2016" in res["model_selection_isolation"]
    assert run_chronological_validation(df, cutoff_year=2025, random_state=42) is None

    larger_df = pd.concat([df, df.assign(Area=df["Area"] + 50.0), df.assign(Area=df["Area"] + 100.0), df.assign(Area=df["Area"] + 150.0)], ignore_index=True)
    tuned_res = run_chronological_validation(larger_df, cutoff_year=2016, random_state=42, run_temporal_tuning=True)
    assert len(tuned_res["temporal_tuning_summary"]) == 3
    assert len(tuned_res["tuned_results"]) == 3
    assert all("Crop_Year <= 2016 only" in t["tuning_scope"] for t in tuned_res["temporal_tuning_summary"])
