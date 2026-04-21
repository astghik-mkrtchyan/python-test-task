import asyncio
import logging
from typing import Any

import httpx
from sqlalchemy.exc import DBAPIError, OperationalError

from app.currency import RateLookupError
from app.db import session_scope
from app.metrics import EVENTS_DEDUPED, EVENTS_FAILED, EVENTS_PROCESSED
from app.processing import persist_transaction_event
from app.schemas import TransactionEvent

logger = logging.getLogger(__name__)

# Quick retries with backoff for blips; arq keeps the job in Redis for longer outages (see worker max_tries).
_MAX_INNER_ATTEMPTS = 8


async def process_transaction(ctx: dict[str, Any], event_dict: dict[str, Any]) -> None:
    event = TransactionEvent.model_validate(event_dict)
    delay = 1.0
    last_exc: BaseException | None = None

    for attempt in range(_MAX_INNER_ATTEMPTS):
        try:
            async with httpx.AsyncClient(timeout=15.0) as http_client:
                async with session_scope() as session:
                    outcome = await persist_transaction_event(
                        session,
                        event,
                        http_client=http_client,
                    )
            if outcome == "inserted":
                EVENTS_PROCESSED.inc()
            else:
                EVENTS_DEDUPED.inc()
            return
        except RateLookupError as e:
            last_exc = e
            logger.warning("rate lookup failed (attempt %s/%s): %s", attempt + 1, _MAX_INNER_ATTEMPTS, e)
        except (OperationalError, DBAPIError, OSError) as e:
            last_exc = e
            logger.warning("database error (attempt %s/%s): %s", attempt + 1, _MAX_INNER_ATTEMPTS, e)

        if attempt < _MAX_INNER_ATTEMPTS - 1:
            await asyncio.sleep(delay)
            delay = min(delay * 2.0, 120.0)

    EVENTS_FAILED.inc()
    assert last_exc is not None
    raise last_exc
