"""Transaction model."""

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Optional, TYPE_CHECKING
from sqlalchemy import String, DateTime, Numeric, Text, Integer, ForeignKey, UniqueConstraint, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID

from app.models.base import Base, UUIDMixin

if TYPE_CHECKING:
    from app.models.trade import Trade


class TransactionType:
    """Transaction type constants."""
    SELL_TO_OPEN = "SELL_TO_OPEN"
    BUY_TO_CLOSE = "BUY_TO_CLOSE"
    BUY_TO_OPEN = "BUY_TO_OPEN"
    SELL_TO_CLOSE = "SELL_TO_CLOSE"
    ASSIGNMENT = "ASSIGNMENT"
    EXERCISE = "EXERCISE"


class Transaction(Base, UUIDMixin):
    """
    Represents a single broker transaction/fill.
    """
    
    __tablename__ = "transactions"
    
    # Trade relationship
    trade_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("trades.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    
    # Source tracking (for deduplication)
    source_connector: Mapped[str] = mapped_column(String(50), nullable=False)
    external_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    
    # Transaction details
    txn_type: Mapped[str] = mapped_column(String(20), nullable=False)
    txn_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    price_per_contract: Mapped[Decimal] = mapped_column(Numeric(10, 4), nullable=False)
    total_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    commission: Mapped[Decimal] = mapped_column(Numeric(8, 2), nullable=False, default=Decimal("0"))
    fees: Mapped[Decimal] = mapped_column(Numeric(8, 2), nullable=False, default=Decimal("0"))
    
    # Raw description from broker
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Timestamp
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=datetime.utcnow,
        nullable=False,
    )
    
    # Relationships
    trade: Mapped["Trade"] = relationship(
        "Trade",
        back_populates="transactions",
    )
    
    __table_args__ = (
        UniqueConstraint("source_connector", "external_id", name="uq_transaction_source_external"),
        Index("idx_transactions_date", "txn_date"),
    )