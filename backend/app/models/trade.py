"""Trade model."""

import uuid
from datetime import date
from decimal import Decimal
from typing import Optional, List, TYPE_CHECKING
from sqlalchemy import String, Date, Numeric, Text, Integer, ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID

from app.models.base import Base, UUIDMixin, TimestampMixin

if TYPE_CHECKING:
    from app.models.wheel_cycle import WheelCycle
    from app.models.transaction import Transaction


class TradeType:
    """Option type constants."""
    PUT = "PUT"
    CALL = "CALL"


class TradeAction:
    """Trade action constants."""
    SELL = "SELL"
    BUY = "BUY"


class TradeName:
    """Trade name/strategy constants."""
    CSP = "CSP"
    COVERED_CALL = "COVERED_CALL"
    NAKED_PUT = "NAKED_PUT"
    NAKED_CALL = "NAKED_CALL"


class CloseType:
    """Trade close type constants."""
    BUY_TO_CLOSE = "BUY_TO_CLOSE"
    EXPIRE_WORTHLESS = "EXPIRE_WORTHLESS"
    ASSIGNED = "ASSIGNED"
    CALLED_AWAY = "CALLED_AWAY"
    ROLL = "ROLL"


class TradeStatus:
    """Trade status constants."""
    OPEN = "OPEN"
    CLOSED = "CLOSED"


class Trade(Base, UUIDMixin, TimestampMixin):
    """
    Represents a single options trade within a wheel cycle.
    """
    
    __tablename__ = "trades"
    
    # Wheel relationship
    wheel_cycle_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("wheel_cycles.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    
    # Roll chain tracking
    parent_trade_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("trades.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    roll_sequence: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    
    # Trade identification
    ticker: Mapped[str] = mapped_column(String(10), nullable=False, index=True)
    trade_type: Mapped[str] = mapped_column(String(4), nullable=False)
    trade_action: Mapped[str] = mapped_column(String(4), nullable=False)
    trade_name: Mapped[str] = mapped_column(String(20), nullable=False)
    
    # Position details
    num_contracts: Mapped[int] = mapped_column(Integer, nullable=False)
    strike_price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    expiration_date: Mapped[date] = mapped_column(Date, nullable=False)
    
    # Entry details
    entry_date: Mapped[date] = mapped_column(Date, nullable=False)
    entry_delta: Mapped[Optional[Decimal]] = mapped_column(Numeric(5, 2), nullable=True)
    entry_iv: Mapped[Optional[Decimal]] = mapped_column(Numeric(5, 2), nullable=True)
    premium_collected: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    buying_power_req: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    break_even_price: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 2), nullable=True)
    
    # Exit details
    exit_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    exit_price: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 2), nullable=True)
    close_type: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    
    # Financials
    commission_total: Mapped[Decimal] = mapped_column(
        Numeric(8, 2), 
        nullable=False, 
        default=Decimal("0"),
    )
    pnl_dollars: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 2), nullable=True)
    
    # Status
    status: Mapped[str] = mapped_column(
        String(10), 
        nullable=False, 
        default=TradeStatus.OPEN,
        index=True,
    )
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Relationships
    wheel_cycle: Mapped["WheelCycle"] = relationship(
        "WheelCycle",
        back_populates="trades",
    )
    
    parent_trade: Mapped[Optional["Trade"]] = relationship(
        "Trade",
        remote_side="Trade.id",
        backref="child_trades",
    )
    
    transactions: Mapped[List["Transaction"]] = relationship(
        "Transaction",
        back_populates="trade",
        cascade="all, delete-orphan",
        order_by="Transaction.txn_date",
    )
    
    __table_args__ = (
        Index("idx_trades_ticker_status", "ticker", "status"),
        Index("idx_trades_expiration", "expiration_date"),
    )
    
    @property
    def is_open(self) -> bool:
        return self.status == TradeStatus.OPEN
    
    @property
    def is_closed(self) -> bool:
        return self.status == TradeStatus.CLOSED
    
    @property
    def days_held(self) -> int:
        end = self.exit_date or date.today()
        return (end - self.entry_date).days
    
    @property
    def dte(self) -> int:
        return (self.expiration_date - date.today()).days
    
    @property
    def premium_return_pct(self) -> Optional[Decimal]:
        if self.premium_collected == 0:
            return None
        exit_cost = self.exit_price or Decimal("0")
        return ((self.premium_collected - exit_cost) / self.premium_collected) * 100
    
    @property
    def bp_return_pct(self) -> Optional[Decimal]:
        if not self.pnl_dollars or self.buying_power_req == 0:
            return None
        return (self.pnl_dollars / self.buying_power_req) * 100
    
    @property
    def daily_return_pct(self) -> Optional[Decimal]:
        prem_ret = self.premium_return_pct
        days = self.days_held
        if prem_ret is None or days == 0:
            return None
        return prem_ret / days