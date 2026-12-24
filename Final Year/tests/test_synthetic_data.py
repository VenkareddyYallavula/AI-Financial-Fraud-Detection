import pytest
from ai_engine.synthetic_data.fallback import generate_fallback, compare_distributions


@pytest.mark.implemented
def test_synthetic_fallback_preserves_schema(synthetic_transactions):
    result = generate_fallback(synthetic_transactions, 20)
    assert len(result) == 20
    assert "is_fraud" in result


@pytest.mark.implemented
def test_distribution_comparison(synthetic_transactions):
    synthetic = generate_fallback(synthetic_transactions, 20)
    result = compare_distributions(synthetic_transactions, synthetic)
    assert isinstance(result, dict)
