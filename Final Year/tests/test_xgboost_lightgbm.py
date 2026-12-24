import pytest
from pathlib import Path


pytestmark = pytest.mark.implemented


def test_xgboost_model_availability_in_training(app_module, synthetic_transactions):
    labels = synthetic_transactions["is_fraud"]
    try:
        models = app_module.train_all(synthetic_transactions)
    except Exception as exc:
        pytest.fail(f"Model training failed: {exc}")
    assert "xgboost" in models
    assert "lightgbm" in models
    assert len(labels) >= 2


def test_missing_feature_preparation_returns_complete_schema(app_module, synthetic_transactions):
    prepared = app_module.prepare_features(synthetic_transactions)
    assert list(prepared.columns) == [
        "amount", "velocity", "frequency", "account_age", "hour", "amount_deviation"
    ]
    assert prepared.isna().sum().sum() == 0
