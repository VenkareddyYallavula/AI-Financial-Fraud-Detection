import pytest
from pydantic import ValidationError
from backend.app.schemas import TransactionInput


@pytest.mark.implemented
def test_valid_transaction_schema(synthetic_transactions):
    row = synthetic_transactions.iloc[0].to_dict()
    payload = TransactionInput(**row)
    assert payload.transaction_id.startswith("TX-")
    assert payload.amount > 0


@pytest.mark.implemented
def test_missing_transaction_id_is_rejected():
    with pytest.raises(ValidationError):
        TransactionInput(amount=100)


@pytest.mark.implemented
@pytest.mark.parametrize("amount", [0, -1, -999.50])
def test_invalid_transaction_amount_is_rejected(amount):
    with pytest.raises(ValidationError):
        TransactionInput(transaction_id="TX-X", amount=amount)


@pytest.mark.implemented
def test_valid_api_prediction(authenticated_client):
    response = authenticated_client.post("/api/predict", json={
        "transaction_id": "TX-API-001",
        "amount": 2500,
        "sender_account": "A1",
        "receiver_account": "B1",
        "transaction_type": "TRANSFER",
    })
    assert response.status_code == 200
    body = response.json()
    assert body["currency"] == "INR"
    assert 0 <= body["probability"] <= 1


@pytest.mark.implemented
def test_invalid_api_payload_returns_422(authenticated_client):
    response = authenticated_client.post("/api/predict", json={"transaction_id": "TX-X", "amount": -10})
    assert response.status_code == 422


@pytest.mark.not_implemented
def test_duplicate_transaction_handling():
    pytest.skip("Duplicate transaction persistence/detection is not implemented")
