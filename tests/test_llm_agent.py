import os
import pytest
from ai_engine.llm_agent.investigation_agent import InvestigationAgent


@pytest.mark.implemented
def test_rule_based_investigation_is_grounded():
    report = InvestigationAgent().investigate(
        {"transaction_id": "TX-001", "amount": 1000, "sender_account": "A1", "receiver_account": "B1"},
        {"probability": 0.75, "risk_category": "High Risk"},
        {"probability": 0.75},
        {"velocity": 2},
    )
    assert report["provider"] == "rule_based"
    assert "proof" in report["relationships"]
    assert "evidence" in report


@pytest.mark.implemented
def test_missing_llm_configuration_falls_back(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "openai")
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    report = InvestigationAgent().investigate(
        {"transaction_id": "TX-002", "amount": 500},
        {"probability": 0.1, "risk_category": "Low Risk"},
        {},
        {},
    )
    assert report["provider"] == "rule_based"
