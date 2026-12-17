"""
Unit & Mock-Integration Tests for Audit Fixes & Metric Consistency
Verifies MAPE threshold filtering, heuristic interval labeling, empty-DB KPI fallbacks,
cached map aggregation, and negative-input resilience without requiring live MongoDB.
"""

from unittest.mock import AsyncMock, MagicMock, patch
import numpy as np
import pytest
from fastapi.testclient import TestClient

from backend.app.auth.jwt_handler import create_access_token
from backend.app.main import app
from backend.app.services.simulation_service import calculate_farm_economics
from ml.training.train_and_evaluate import calculate_mape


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
