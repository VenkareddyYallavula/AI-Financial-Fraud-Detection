import pytest
import pandas as pd
from ai_engine.federated_learning.simulation import federated_simulation


@pytest.mark.implemented
def test_federated_simulation_runs(synthetic_transactions):
    result = federated_simulation(synthetic_transactions, partitions=2)
    assert result["institutions"] == 2
    assert len(result["average_coef"]) == len(result["feature_names"])
    assert "FedAvg" in result["aggregated_model"]


@pytest.mark.implemented
def test_invalid_partition_count():
    frame = pd.DataFrame({"amount": [1, 2], "is_fraud": [0, 1]})
    result = federated_simulation(frame, partitions=1)
    assert result["institutions"] == 1
