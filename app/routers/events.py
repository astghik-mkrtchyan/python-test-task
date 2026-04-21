from fastapi import APIRouter

from app.deps import ArqPoolDep
from app.schemas import TransactionEvent, event_to_jsonable

router = APIRouter(tags=["events"])


@router.post("/events", status_code=202)
async def receive_event(event: TransactionEvent, pool: ArqPoolDep) -> dict[str, str]:
    await pool.enqueue_job("process_transaction", event_to_jsonable(event))
    return {"status": "accepted"}
