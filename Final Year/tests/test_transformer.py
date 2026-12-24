import pytest
from ai_engine.transformer.sequence_model import TransactionTransformer


@pytest.mark.implemented
def test_transformer_accepts_transaction_sequence():
    import torch

    model = TransactionTransformer(feature_dimension=6, hidden_dimension=16)
    result = model(torch.randn(4, 20, 6))
    assert tuple(result.shape) == (4,)
    assert bool(((result >= 0) & (result <= 1)).all())
