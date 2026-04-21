from datetime import datetime
from decimal import Decimal
from unittest.mock import MagicMock

import httpx
import pytest

from app.currency import RateLookupError, amount_to_usd, _static_convert_or_raise


@pytest.mark.asyncio
async def test_usd_amount_unchanged() -> None:
    out = await amount_to_usd(Decimal("99.5"), "USD", client=None)
    assert out == Decimal("99.5")


@pytest.mark.asyncio
async def test_frankfurter_rate_applied(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[object] = []

    async def fake_get(self: httpx.AsyncClient, url: str, params: object = None) -> MagicMock:
        calls.append((url, params))
        r = MagicMock()
        r.status_code = 200
        r.json = lambda: {"rates": {"USD": "2.0"}}
        return r

    monkeypatch.setattr(httpx.AsyncClient, "get", fake_get, raising=False)
    client = httpx.AsyncClient()
    out = await amount_to_usd(Decimal("10"), "EUR", client=client)
    await client.aclose()
    assert out == Decimal("20.00000000")


@pytest.mark.asyncio
async def test_api_failure_uses_static_map(monkeypatch: pytest.MonkeyPatch) -> None:
    async def boom(self: httpx.AsyncClient, *a: object, **kw: object) -> None:
        raise httpx.ConnectError("down")

    monkeypatch.setattr(httpx.AsyncClient, "get", boom, raising=False)
    client = httpx.AsyncClient()
    out = await amount_to_usd(Decimal("100"), "EUR", client=client)
    await client.aclose()
    assert out == Decimal("108.00000000")


def test_static_unknown_currency_raises() -> None:
    with pytest.raises(RateLookupError):
        _static_convert_or_raise(Decimal("1"), "ZZZ")


def test_static_known_currency() -> None:
    assert _static_convert_or_raise(Decimal("100"), "GBP") == Decimal("127.00000000")


def test_event_timestamp_naive_accepted() -> None:
    from app.schemas import TransactionEvent

    e = TransactionEvent(
        id="x",
        user_id="u",
        amount=Decimal("1"),
        currency="USD",
        timestamp=datetime(2024, 1, 1, 12, 0, 0),
    )
    assert e.currency == "USD"
