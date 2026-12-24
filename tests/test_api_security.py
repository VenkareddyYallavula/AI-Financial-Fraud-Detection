import pytest


@pytest.mark.implemented
def test_public_health_is_available(client):
    response = client.get("/api/health")
    assert response.status_code == 200


@pytest.mark.implemented
def test_private_api_requires_authentication(client):
    response = client.get("/api/analytics/summary")
    assert response.status_code == 401


@pytest.mark.implemented
def test_invalid_login_is_rejected(client):
    response = client.post("/api/auth/login", json={
        "email": "unknown@example.com",
        "password": "WrongPassword@123",
    })
    assert response.status_code == 401


@pytest.mark.implemented
def test_demo_login_sets_session(authenticated_client):
    response = authenticated_client.get("/api/auth/me")
    assert response.status_code == 200
    assert "role" in response.json()
