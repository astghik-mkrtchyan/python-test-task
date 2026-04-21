from datetime import datetime
from decimal import Decimal

from fastapi import APIRouter, Query
from sqlalchemy import func, select

from app.deps import SessionDep
from app.models import TransactionRecord
from app.schemas import PaginatedTransactions, TransactionRow, UserSummary

router = APIRouter(tags=["users"])


@router.get("/users/{user_id}/summary", response_model=UserSummary)
async def user_summary(user_id: str, session: SessionDep) -> UserSummary:
    total = await session.scalar(
        select(func.coalesce(func.sum(TransactionRecord.amount_usd), 0)).where(
            TransactionRecord.user_id == user_id
        )
    )
    count = await session.scalar(
        select(func.count()).select_from(TransactionRecord).where(TransactionRecord.user_id == user_id)
    )
    return UserSummary(
        user_id=user_id,
        total_usd=Decimal(str(total or 0)),
        transaction_count=int(count or 0),
    )


@router.get("/users/{user_id}/transactions", response_model=PaginatedTransactions)
async def user_transactions(
    user_id: str,
    session: SessionDep,
    from_: datetime | None = Query(None, alias="from"),
    to: datetime | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> PaginatedTransactions:
    filters = [TransactionRecord.user_id == user_id]
    if from_ is not None:
        filters.append(TransactionRecord.event_timestamp >= from_)
    if to is not None:
        filters.append(TransactionRecord.event_timestamp <= to)

    total = int(
        await session.scalar(
            select(func.count()).select_from(TransactionRecord).where(*filters)
        )
        or 0
    )

    result = await session.execute(
        select(TransactionRecord)
        .where(*filters)
        .order_by(TransactionRecord.event_timestamp.desc())
        .offset(offset)
        .limit(limit)
    )
    rows = result.scalars().all()
    items = [
        TransactionRow(
            event_id=r.event_id,
            user_id=r.user_id,
            amount_original=r.amount_original,
            currency=r.currency,
            amount_usd=r.amount_usd,
            timestamp=r.event_timestamp,
        )
        for r in rows
    ]
    return PaginatedTransactions(items=items, total=total, limit=limit, offset=offset)
