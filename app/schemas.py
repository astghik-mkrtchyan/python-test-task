from datetime import datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, Field


class TransactionEvent(BaseModel):
    id: str = Field(..., min_length=1, max_length=64)
    user_id: str = Field(..., min_length=1, max_length=64)
    amount: Decimal = Field(...)
    currency: str = Field(..., min_length=3, max_length=8)
    timestamp: datetime


class UserSummary(BaseModel):
    user_id: str
    total_usd: Decimal
    transaction_count: int


class TransactionRow(BaseModel):
    event_id: str
    user_id: str
    amount_original: Decimal
    currency: str
    amount_usd: Decimal
    timestamp: datetime

    model_config = {"from_attributes": True}


class PaginatedTransactions(BaseModel):
    items: list[TransactionRow]
    total: int
    limit: int
    offset: int


def event_to_jsonable(event: TransactionEvent) -> dict[str, Any]:
    return {
        "id": event.id,
        "user_id": event.user_id,
        "amount": str(event.amount),
        "currency": event.currency.upper(),
        "timestamp": event.timestamp.isoformat(),
    }
