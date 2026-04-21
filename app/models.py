from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, Numeric, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class TransactionRecord(Base):
    __tablename__ = "transactions"

    event_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = mapped_column(String(64), index=True)
    amount_original: Mapped[Decimal] = mapped_column(Numeric(24, 8))
    currency: Mapped[str] = mapped_column(String(8))
    amount_usd: Mapped[Decimal] = mapped_column(Numeric(24, 8))
    event_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    raw_payload: Mapped[str | None] = mapped_column(Text, nullable=True)
