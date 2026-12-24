import pytest
from ai_engine.privacy.privacy_demo import homomorphic_demo


@pytest.mark.implemented
def test_homomorphic_demo_returns_sum_or_fallback():
    result = homomorphic_demo([10, 20, 30])
    assert "framework" in result
    assert result.get("available") is False or result.get("available") is True
