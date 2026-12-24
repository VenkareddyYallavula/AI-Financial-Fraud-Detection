import pytest
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score
from ai_engine.machine_learning.baseline_models import evaluate


@pytest.mark.implemented
def test_controlled_metric_calculation():
    y_true = [0, 0, 1, 1]
    y_pred = [0, 1, 1, 1]
    assert accuracy_score(y_true, y_pred) == 0.75
    assert precision_score(y_true, y_pred) == 2 / 3
    assert recall_score(y_true, y_pred) == 1.0
    assert f1_score(y_true, y_pred) == 0.8


@pytest.mark.implemented
def test_model_evaluation_keys(app_module, synthetic_transactions):
    models = app_module.train_all(synthetic_transactions)
    metrics = evaluate(models, synthetic_transactions)
    assert models
    assert "random_forest" in metrics
