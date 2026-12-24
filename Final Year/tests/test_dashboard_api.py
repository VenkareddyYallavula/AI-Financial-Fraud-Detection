import pytest


@pytest.mark.implemented
def test_empty_dashboard_handling(app_module, authenticated_client):
    app_module.app_state["frame"] = app_module.pd.DataFrame()
    response = authenticated_client.get("/api/analytics/summary")
    assert response.status_code == 200
    assert response.json()["total_transactions"] == 0


@pytest.mark.implemented
def test_transaction_list_endpoint(authenticated_client):
    response = authenticated_client.get("/api/transactions?page=1&page_size=5")
    assert response.status_code == 200
    assert {"items", "total", "page", "page_size"} <= set(response.json())


@pytest.mark.implemented
def test_dashboard_graph_endpoint(authenticated_client):
    response = authenticated_client.get("/api/graph/all")
    assert response.status_code == 200
    assert "nodes" in response.json()
    assert "edges" in response.json()


@pytest.mark.implemented
def test_model_performance_endpoint(authenticated_client):
    response = authenticated_client.get("/api/models/performance")
    assert response.status_code == 200


@pytest.mark.implemented
def test_invalid_transaction_page_is_rejected(authenticated_client):
    response = authenticated_client.get("/api/transactions?page=0")
    assert response.status_code == 422


@pytest.mark.implemented
def test_transaction_search_by_id(app_module, authenticated_client):
    app_module.app_state["frame"] = app_module.pd.DataFrame([
        {
            "transaction_id": "TXN-SEARCH-001",
            "sender_account": "ACC-A",
            "receiver_account": "ACC-B",
            "amount": 1000,
            "timestamp": "2026-01-01",
            "velocity": 2,
            "frequency": 3,
            "account_age": 400,
            "hour": 10,
            "amount_deviation": 0.2,
            "is_fraud": 0,
        }
    ])
    response = authenticated_client.get("/api/transactions?search=TXN-SEARCH")
    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert response.json()["items"][0]["transaction_id"] == "TXN-SEARCH-001"


@pytest.mark.implemented
def test_transaction_search_by_account(app_module, authenticated_client):
    app_module.app_state["frame"] = app_module.pd.DataFrame([
        {
            "transaction_id": "TXN-ACC",
            "sender_account": "ACC-UNIQUE",
            "receiver_account": "ACC-B",
            "amount": 1000,
            "timestamp": "2026-01-01",
            "velocity": 2,
            "frequency": 3,
            "account_age": 400,
            "hour": 10,
            "amount_deviation": 0.2,
            "is_fraud": 0,
        }
    ])
    response = authenticated_client.get("/api/transactions?search=ACC-UNIQUE")
    assert response.status_code == 200
    assert response.json()["total"] == 1
