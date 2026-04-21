from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.processing import persist_transaction_event
from app.schemas import TransactionEvent


def _event() -> TransactionEvent:
    return TransactionEvent(
        id="evt-1",
        user_id="user-a",
        amount=Decimal("25.00"),
        currency="USD",
        timestamp=datetime(2024, 6, 1, 12, 0, 0, tzinfo=timezone.utc),
    )


@pytest.mark.asyncio
async def test_persist_inserts_once(monkeypatch: pytest.MonkeyPatch) -> None:
    async def fake_to_usd(*a: object, **kw: object) -> Decimal:
        return Decimal("25.00")

    monkeypatch.setattr("app.processing.amount_to_usd", fake_to_usd)

    session = AsyncMock()
    res_ok = MagicMock()
    res_ok.scalar_one_or_none.return_value = "evt-1"
    session.execute = AsyncMock(return_value=res_ok)

    out = await persist_transaction_event(session, _event(), http_client=MagicMock())
    assert out == "inserted"
    session.execute.assert_called_once()


@pytest.mark.asyncio
async def test_persist_duplicate_skips(monkeypatch: pytest.MonkeyPatch) -> None:
    async def fake_to_usd(*a: object, **kw: object) -> Decimal:
        return Decimal("25.00")

    monkeypatch.setattr("app.processing.amount_to_usd", fake_to_usd)

    session = AsyncMock()
    res_dup = MagicMock()
    res_dup.scalar_one_or_none.return_value = None
    session.execute = AsyncMock(return_value=res_dup)

    out = await persist_transaction_event(session, _event(), http_client=MagicMock())
    assert out == "duplicate"
