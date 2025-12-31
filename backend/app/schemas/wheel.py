"""Pydantic schemas for Wheel Cycles."""

from datetime import date
from decimal import Decimal
from typing import Optional, List
from uuid import UUID
from pydantic import Field

from app.schemas.common import BaseSchema, TimestampSchema


class WheelCycleBase(BaseSchema):
    """Base wheel cycle fields."""
    
    ticker: str = Field(..., max_length=10)
    notes: Optional[str] = None


class WheelCycleCreate(WheelCycleBase):
    """Schema for creating a wheel cycle."""
    
    pass


class WheelCycleUpdate(BaseSchema):
    """Schema for updating a wheel cycle."""
    
    notes: Optional[str] = None
    status: Optional[str] = None


class WheelCycleInDB(WheelCycleBase, TimestampSchema):
    """Wheel cycle as stored in database."""
    
    id: UUID
    status: str
    total_premium_collected: Decimal
    total_pnl: Decimal
    total_bp_used: Decimal
    total_commission: Decimal
    first_entry_date: Optional[date]
    last_exit_date: Optional[date]


class WheelCycleResponse(WheelCycleInDB):
    """Wheel cycle response with computed fields."""
    
    total_days_held: Optional[int] = None
    
    # Computed aggregates for display
    premium_return_pct: Optional[Decimal] = None
    bp_return_pct: Optional[Decimal] = None
    daily_return_pct: Optional[Decimal] = None
    
    # Most recent trade info for table display
    current_trade_type: Optional[str] = None
    current_strike: Optional[Decimal] = None
    current_expiration: Optional[date] = None
    current_dte: Optional[int] = None
    num_rolls: int = 0


# Forward reference for circular import
from app.schemas.trade import TradeResponse


class WheelCycleWithTrades(WheelCycleResponse):
    """Wheel cycle with nested trades for expanded view."""
    
    trades: List["TradeResponse"] = []


# Update forward refs
WheelCycleWithTrades.model_rebuild()