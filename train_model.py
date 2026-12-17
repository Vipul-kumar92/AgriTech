"""
Emergency Fallback Model Bootstrap Script
NOTE: Trains an untuned baseline RandomForestRegressor (n_estimators=100, max_depth=20)
on 100% of cleaned_crop_yield.csv strictly as an emergency fallback when evaluated
research artifacts (`ml/models/crop_yield_model_v1.0.joblib`) are absent.
Emergency bootstrap models are saved to separate filenames (`crop_yield_model_emergency.joblib`
and `metadata_emergency.json`) and are NEVER marked as holdout-evaluated metrics.

For reproducible benchmarked research artifacts and holdout metrics, run:
    python ml/training/train_and_evaluate.py
"""

import json
import os
import sys
import time
from datetime import datetime
import joblib
import pandas as pd
from sklearn.pipeline import Pipeline
from sklearn.ensemble import RandomForestRegressor

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from ml.training.train_and_evaluate import build_preprocessor, compute_feature_importance, compute_sha256

DATA_PATH = os.path.join(BASE_DIR, "ml", "data", "processed", "cleaned_crop_yield.csv")
MODEL_DIR = os.path.join(BASE_DIR, "ml", "models")
EMERGENCY_MODEL_PATH = os.path.join(MODEL_DIR, "crop_yield_model_emergency.joblib")
EMERGENCY_METADATA_PATH = os.path.join(MODEL_DIR, "metadata_emergency.json")


def train_quick(
    data_path=DATA_PATH,
    model_path=EMERGENCY_MODEL_PATH,
    metadata_path=EMERGENCY_METADATA_PATH,
):
    if not os.path.exists(data_path):
        print(f"Error: Dataset not found at {data_path}")
        sys.exit(1)

    print("======================================================================")
    print("Training Emergency Fallback Bootstrap Model (Full-Dataset Baseline RF)")
    print("======================================================================")
    print(f"Loading dataset from {data_path}...")
    df = pd.read_csv(data_path)
    print(f"Loaded {len(df):,} records.")

    categorical = ['Crop', 'Season', 'State']
    numerical = ['Area', 'Annual_Rainfall', 'Fertilizer_per_Ha', 'Pesticide_per_Ha', 'Crop_Year']
    features = categorical + numerical
    target = 'Yield'

    X = df[features]
    y = df[target]

    print("Building Scikit-Learn Pipeline with ColumnTransformer & OneHotEncoder...")
    pipeline = Pipeline([
        ('preprocessor', build_preprocessor()),
        ('regressor', RandomForestRegressor(
            n_estimators=100,
            max_depth=20,
            random_state=42,
            n_jobs=-1
        ))
    ])

    print("Fitting emergency bootstrap model on 100% of records...")
    t0 = time.time()
    pipeline.fit(X, y)
    duration = time.time() - t0
    print(f"Training completed in {duration:.2f} seconds!")

    imp_report = compute_feature_importance(pipeline, categorical, numerical)

    os.makedirs(os.path.dirname(model_path), exist_ok=True)
    joblib.dump(pipeline, model_path)
    print(f"Emergency model saved to {model_path}")

    emergency_meta = {
        "model_name": "Random Forest Regressor (Emergency Bootstrap - Untuned Full Dataset)",
        "estimator_class": "RandomForestRegressor",
        "version": "emergency-bootstrap",
        "filename": os.path.basename(model_path),
        "is_emergency_bootstrap": True,
        "trained_on_full_dataset": True,
        "holdout_metrics_available": False,
        "training_records": int(len(df)),
        "test_records": 0,
        "trained_at": datetime.now().isoformat(),
        "data_checksums": {"processed_csv_sha256": compute_sha256(data_path)},
        "target_variable": target,
        "target_unit": "tonnes/hectare",
        "metrics": None,
        "cross_validation": None,
        "feature_importance_status": {
            "available": imp_report["available"],
            "method": imp_report["method"],
            "reason": imp_report.get("reason"),
        },
        "feature_importance_percent": imp_report["importances"],
        "warning": "Emergency full-dataset bootstrap model; holdout research test metrics do not apply.",
    }
    with open(metadata_path, "w", encoding="utf-8") as f:
        json.dump(emergency_meta, f, indent=2)
    print(f"Emergency metadata saved to {metadata_path}")
    print("======================================================================")
    return emergency_meta


if __name__ == "__main__":
    train_quick()
