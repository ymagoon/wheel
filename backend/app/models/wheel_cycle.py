"""Wheel cycle model."""

from datetime import date
from decimal import Decimal
from typing import Optional, List, TYPE_CHECKING
from sqlalchemy import String, Date, Numeric, Text, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, UUIDMixin, TimestampMixin

if TYPE_CHECKING:
    from app.models.trade import Trade


class WheelCycleStatus:
    """Wheel cycle status constants."""
    OPEN = "OPEN"
    ASSIGNED = "ASSIGNED"
    CLOSED = "CLOSED"


class WheelCycle(Base, UUIDMixin, TimestampMixin):
    """
    Represents a complete wheel cycle on a ticker.
    
    A wheel cycle groups all related trades (CSPs, covered calls, rolls)
    for tracking aggregate performance from start to finish.
    """
    
    __tablename__ = "wheel_cycles"
    
    # Core fields
    ticker: Mapped[str] = mapped_column(String(10), nullable=False, index=True)
    status: Mapped[str] = mapped_column(
        String(20), 
        nullable=False, 
        default=WheelCycleStatus.OPEN,
        index=True,
    )
    
    # Denormalized aggregates (updated when trades change)
    total_premium_collected: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), 
        nullable=False, 
        default=Decimal("0"),
    )
    total_pnl: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), 
        nullable=False, 
        default=Decimal("0"),
    )
    total_bp_used: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), 
        nullable=False, 
        default=Decimal("0"),
    )
    total_commission: Mapped[Decimal] = mapped_column(
        Numeric(8, 2),
        nullable=False,
        default=Decimal("0"),
    )
    
    # Date tracking
    first_entry_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    last_exit_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    
    # User notes
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Relationships
    trades: Mapped[List["Trade"]] = relationship(
        "Trade",
        back_populates="wheel_cycle",
        cascade="all, delete-orphan",
        order_by="Trade.entry_date",
    )
    
    __table_args__ = (
        Index("idx_wheel_cycles_ticker_status", "ticker", "status"),
    )
    
    @property
    def total_days_held(self) -> Optional[int]:
        """Calculate total days from first entry to last exit (or today)."""
        if not self.first_entry_date:
            return None
        end_date = self.last_exit_date or date.today()
        return (end_date - self.first_entry_date).days
    
    @property
    def is_open(self) -> bool:
        return self.status == WheelCycleStatus.OPEN
    
    @property
    def is_assigned(self) -> bool:
        return self.status == WheelCycleStatus.ASSIGNED
    
    @property
    def is_closed(self) -> bool:
        return self.status == WheelCycleStatus.CLOSED