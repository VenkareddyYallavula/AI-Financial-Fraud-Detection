import pytest
from ai_engine.explainability.explain import dice_style_counterfactual


@pytest.mark.implemented
def test_counterfactual_does_not_change_immutable_fields():
    result = dice_style_counterfactual({
        "amount": 1000,
        "velocity": 5,
        "transaction_id": "TX-001",
        "timestamp": "2026-01-01",
    })
    names = {item["feature"] for item in result["changes"]}
    assert "amount" in names
    assert "velocity" in names
    assert "transaction_id" not in names
    assert "timestamp" not in names
