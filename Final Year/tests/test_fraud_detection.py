import pytest
from backend.app.main import risk_category


@pytest.mark.implemented
@pytest.mark.parametrize(("probability", "expected"), [
    (0.10, "Low Risk"),
    (0.50, "Medium Risk"),
    (0.75, "High Risk"),
    (0.95, "Critical Risk"),
])
def test_risk_categories(probability, expected):
    assert risk_category(probability) == expected


@pytest.mark.implemented
def test_prediction_probability_range(authenticated_client):
    response = authenticated_client.post("/api/predict", json={
        "transaction_id": "TX-RISK",
        "amount": 10000,
    })
    assert response.status_code == 200
    probability = response.json()["probability"]
    assert isinstance(probability, float)
    assert 0.0 <= probability <= 1.0


@pytest.mark.implemented
def test_normal_and_suspicious_feature_probability(app_module, synthetic_transactions):
    features = app_module.prepare_features(synthetic_transactions)
    normal = app_module.choose_probability(features.iloc[[0]])
    suspicious = app_module.choose_probability(features.iloc[[1]])
    assert 0 <= normal <= 1
    assert 0 <= suspicious <= 1
