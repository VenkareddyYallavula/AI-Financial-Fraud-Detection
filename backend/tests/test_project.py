import pandas as pd
from ai_engine.preprocessing import chronological_split, profile
from ai_engine.temporal_graph.graph_builder import build_transaction_graph
from ai_engine.llm_agent.investigation_agent import InvestigationAgent
from ai_engine.explainability.explain import shap_style_explanation, dice_style_counterfactual
from ai_engine.privacy.privacy_demo import homomorphic_demo
from backend.app.main import password_hash, password_verify


def test_chronological_split_is_non_overlapping():
    frame = pd.DataFrame({"timestamp": pd.date_range("2026-01-01", periods=100, freq="min")})
    train, validation, test = chronological_split(frame)
    assert len(train) == 70
    assert len(validation) == 15
    assert len(test) == 15


def test_profile_counts_labels():
    frame = pd.DataFrame({"is_fraud": [0, 1, 0, 1], "amount": [10, 20, 30, 40]})
    result = profile(frame)
    assert result.fraud_count == 2
    assert result.legitimate_count == 2


def test_graph_builder():
    frame = pd.DataFrame([{
        "transaction_id": "TX1", "timestamp": "2026-01-01", "amount": 100,
        "sender_account": "A1", "receiver_account": "A2", "merchant_id": "M1",
        "is_fraud": 1,
    }])
    graph = build_transaction_graph(frame)
    assert len(graph["nodes"]) == 3
    assert graph["edges"][0]["is_fraud"] == 1


def test_explanation_and_counterfactual():
    explanation = shap_style_explanation({"amount": 1000, "velocity": 4}, 0.8)
    counterfactual = dice_style_counterfactual({"amount": 1000, "velocity": 4})
    assert explanation["probability"] == 0.8
    assert len(counterfactual["changes"]) == 2


def test_rule_based_investigation():
    report = InvestigationAgent().investigate(
        {"transaction_id": "TX1", "amount": 1000, "sender_account": "A1", "receiver_account": "A2"},
        {"probability": 0.8, "risk_category": "High Risk"},
        {}, {},
    )
    assert report["provider"] == "rule_based"
    assert "probability" in report["why_flagged"] or "risk" in report["why_flagged"]


def test_privacy_fallback_returns_number():
    result = homomorphic_demo([10, 20])
    assert isinstance(result.get("fallback_sum", result.get("decrypted_sum")), float)


def test_password_hash_round_trip():
    encoded = password_hash("TestPassword@123")
    assert password_verify("TestPassword@123", encoded)
    assert not password_verify("WrongPassword@123", encoded)
