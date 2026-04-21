import json
from typing import Literal

import httpx
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.currency import amount_to_usd
from app.models import TransactionRecord
from app.schemas import TransactionEvent

PersistOutcome = Literal["inserted", "duplicate"]


async def persist_transaction_event(
    session: AsyncSession,
    event: TransactionEvent,
    *,
    http_client: httpx.AsyncClient | None = None,
) -> PersistOutcome:
    amount_usd = await amount_to_usd(event.amount, event.currency, client=http_client)
    payload_json = json.dumps(
        {
            "id": event.id,
            "user_id": event.user_id,
            "amount": str(event.amount),
            "currency": event.currency,
            "timestamp": event.timestamp.isoformat(),
        }
    )
    # Primary key = client event id → duplicate deliveries become no-ops (idempotent sink).
    stmt = (
        insert(TransactionRecord)
        .values(
            event_id=event.id,
            user_id=event.user_id,
            amount_original=event.amount,
            currency=event.currency.upper(),
            amount_usd=amount_usd,
            event_timestamp=event.timestamp,
            raw_payload=payload_json,
        )
        .on_conflict_do_nothing(index_elements=[TransactionRecord.event_id])
        .returning(TransactionRecord.event_id)
    )
    result = await session.execute(stmt)
    row = result.scalar_one_or_none()
    if row is not None:
        return "inserted"
    return "duplicate"
