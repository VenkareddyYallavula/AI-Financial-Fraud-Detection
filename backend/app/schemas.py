from datetime import datetime
from pydantic import BaseModel, Field


class TransactionInput(BaseModel):
    transaction_id: str = Field(min_length=1)
    timestamp: datetime | None = None
    amount: float = Field(gt=0)
    sender_account: str | None = None
    receiver_account: str | None = None
    merchant_id: str | None = None
    device_id: str | None = None
    transaction_type: str | None = None
    location: str | None = None
    is_fraud: int | None = None
