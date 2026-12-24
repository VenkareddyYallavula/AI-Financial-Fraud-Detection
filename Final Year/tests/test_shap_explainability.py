import pytest
from ai_engine.explainability.explain import shap_style_explanation


@pytest.mark.implemented
def test_feature_contribution_output():
    result = shap_style_explanation(
        {"amount": 1000, "velocity": 5, "frequency": 3, "account_age": 400},
        0.72,
    )
    assert result["probability"] == 0.72
    assert {"feature", "value", "contribution"} <= set(result["features"][0])


@pytest.mark.implemented
def test_explanation_api(authenticated_client):
    response = authenticated_client.get("/api/explanations/TXN-000000")
    assert response.status_code in (200, 404)
