"""Position model for current holdings snapshot."""

from datetime import datetime, date
from decimal import Decimal
from typing import Optional
from sqlalchemy import String, DateTime, Date, Numeric, Integer
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, UUIDMixin


class Position(Base, UUIDMixin):
    """
    Current positions snapshot from broker.
    
    Refreshed on each sync. Used for open P/L calculations
    and reconciliation.
    """
    
    __tablename__ = "positions"
    
    source_connector: Mapped[str] = mapped_column(String(50), nullable=False)
    ticker: Mapped[str] = mapped_column(String(10), nullable=False, index=True)
    position_type: Mapped[str] = mapped_column(String(10), nullable=False)  # SHARES, OPTION
    
    # Option details (null for shares)
    option_type: Mapped[Optional[str]] = mapped_column(String(4), nullable=True)  # PUT, CALL
    strike_price: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 2), nullable=True)
    expiration_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    
    # Position data
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    average_cost: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 4), nullable=True)
    market_value: Mapped[Optional[Decimal]] = mapped_column(Numeric(12, 2), nullable=True)
    unrealized_pnl: Mapped[Optional[Decimal]] = mapped_column(Numeric(12, 2), nullable=True)
    
    last_synced_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=datetime.utcnow,
        nullable=False,
    )