import pytest
from ai_engine.adversarial.art_module import robustness_summary


@pytest.mark.implemented
def test_proxy_robustness_metrics():
    result = robustness_summary(0.92, 0.81)
    assert abs(result["accuracy_drop"] - 0.11) < 0.001
    assert result["art_available"] is False


@pytest.mark.not_implemented
def test_ibm_art_attack_execution():
    pytest.skip("IBM ART is not installed or integrated")
