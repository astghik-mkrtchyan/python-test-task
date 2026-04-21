import logging
from decimal import Decimal

import httpx

from app.config import FRANKFURTER_BASE

logger = logging.getLogger(__name__)

# Used only when Frankfurter is down or returns no rate for this currency (unknown codes still fail → retry).
_STATIC_TO_USD: dict[str, Decimal] = {
    "USD": Decimal("1"),
    "EUR": Decimal("1.08"),
    "GBP": Decimal("1.27"),
    "JPY": Decimal("0.0067"),
    "CHF": Decimal("1.12"),
}


class RateLookupError(Exception):
    pass


async def amount_to_usd(amount: Decimal, currency: str, client: httpx.AsyncClient | None = None) -> Decimal:
    c = (currency or "").upper().strip()
    if c == "USD":
        return amount

    own_client = client is None
    if own_client:
        client = httpx.AsyncClient(timeout=10.0)

    try:
        # Frankfurter: 1 unit of `from` priced in `to` (here USD per 1 unit of c).
        url = f"{FRANKFURTER_BASE.rstrip('/')}/latest"
        params = {"from": c, "to": "USD"}
        r = await client.get(url, params=params)
        if r.status_code != 200:
            logger.warning("Frankfurter returned %s", r.status_code)
            return _static_convert_or_raise(amount, c)
        data = r.json()
        rates = data.get("rates") or {}
        rate = rates.get("USD")
        if rate is None:
            return _static_convert_or_raise(amount, c)
        return (amount * Decimal(str(rate))).quantize(Decimal("0.00000001"))
    except (httpx.HTTPError, ValueError, KeyError) as e:
        logger.warning("Rate lookup failed (%s)", e)
        return _static_convert_or_raise(amount, c)
    finally:
        if own_client:
            await client.aclose()


def _static_convert_or_raise(amount: Decimal, currency: str) -> Decimal:
    if currency == "USD":
        return amount
    rate = _STATIC_TO_USD.get(currency)
    if rate is None:
        raise RateLookupError(f"No FX rate available for {currency}")
    return (amount * rate).quantize(Decimal("0.00000001"))
