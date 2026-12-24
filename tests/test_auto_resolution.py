import pytest


@pytest.mark.implemented
def test_analyze_low_risk_transaction(authenticated_client, app_module, synthetic_transactions):
    app_module.app_state["frame"] = synthetic_transactions
    app_module.app_state["models"] = {}
    response = authenticated_client.post("/api/resolution/analyze/TX-001")
    assert response.status_code in (200, 409)
    if response.status_code == 200:
        body = response.json()
        assert body["transaction_id"] == "TX-001"
        assert "risk_score" in body
        assert "evidence" in body
        assert body["human_approval_required"] is True or body["human_approval_required"] is False


@pytest.mark.implemented
def test_duplicate_resolution_prevented(authenticated_client, app_module, synthetic_transactions):
    app_module.app_state["frame"] = synthetic_transactions
    app_module.app_state["models"] = {}
    first = authenticated_client.post("/api/resolution/analyze/TX-001")
    second = authenticated_client.post("/api/resolution/analyze/TX-001")
    assert first.status_code in (200, 409)
    assert second.status_code in (200, 409)
    if first.status_code == 200:
        assert second.status_code == 409


@pytest.mark.implemented
def test_resolution_dashboard(authenticated_client):
    response = authenticated_client.get("/api/resolution/dashboard")
    assert response.status_code == 200
    body = response.json()
    assert body["total_cases"] >= 0
    assert "risk_distribution" in body


@pytest.mark.implemented
def test_resolution_case_list(authenticated_client):
    response = authenticated_client.get("/api/resolution/cases")
    assert response.status_code == 200
    assert "items" in response.json()


@pytest.mark.implemented
def test_incorrect_resolution_transaction_id(authenticated_client):
    response = authenticated_client.post("/api/resolution/analyze/TX-NOT-FOUND")
    assert response.status_code == 404


@pytest.mark.implemented
def test_human_approval_workflow(authenticated_client, app_module, synthetic_transactions):
    app_module.app_state["frame"] = synthetic_transactions
    app_module.app_state["models"] = {}
    created = authenticated_client.post("/api/resolution/analyze/TX-002")
    if created.status_code == 409:
        transaction_id = "TX-002"
    else:
        assert created.status_code == 200
        transaction_id = created.json()["transaction_id"]
    response = authenticated_client.post(
        f"/api/resolution/approve/{transaction_id}",
        json={"action": "hold_for_review", "approved_by": "Test Investigator", "notes": "Synthetic test"},
    )
    assert response.status_code == 200
    assert response.json()["resolution_status"] == "awaiting_review"
