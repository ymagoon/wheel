"""Pydantic schemas for Trades."""

from datetime import date
from decimal import Decimal
from typing import Optional, List
from uuid import UUID
from pydantic import Field, field_validator

from app.schemas.common import BaseSchema, TimestampSchema
from app.models.trade import TradeType, TradeAction, TradeName, CloseType


class TradeBase(BaseSchema):
    """Base trade fields."""
    
    ticker: str = Field(..., max_length=10)
    trade_type: str = Field(..., description="PUT or CALL")
    trade_action: str = Field(default="SELL")
    trade_name: str = Field(..., description="CSP, COVERED_CALL, etc.")
    num_contracts: int = Field(..., gt=0)
    strike_price: Decimal = Field(..., gt=0)
    expiration_date: date
    entry_date: date
    entry_delta: Optional[Decimal] = Field(None, ge=-1, le=0)
    entry_iv: Optional[Decimal] = Field(None, ge=0)
    premium_collected: Decimal = Field(..., ge=0)
    buying_power_req: Decimal = Field(..., ge=0)
    break_even_price: Optional[Decimal] = None
    notes: Optional[str] = None
    
    @field_validator("trade_type")
    @classmethod
    def validate_trade_type(cls, v: str) -> str:
        if v.upper() not in [TradeType.PUT, TradeType.CALL]:
            raise ValueError("trade_type must be PUT or CALL")
        return v.upper()
    
    @field_validator("trade_name")
    @classmethod
    def validate_trade_name(cls, v: str) -> str:
        valid = [TradeName.CSP, TradeName.COVERED_CALL, TradeName.NAKED_PUT, TradeName.NAKED_CALL]
        if v.upper() not in valid:
            raise ValueError(f"trade_name must be one of {valid}")
        return v.upper()


class TradeCreate(TradeBase):
    """Schema for creating a trade."""
    
    wheel_cycle_id: Optional[UUID] = None  # If None, create new wheel
    commission_total: Decimal = Field(default=Decimal("0"), ge=0)


class TradeUpdate(BaseSchema):
    """Schema for updating a trade."""
    
    entry_delta: Optional[Decimal] = None
    entry_iv: Optional[Decimal] = None
    notes: Optional[str] = None
    commission_total: Optional[Decimal] = None


class TradeClose(BaseSchema):
    """Schema for closing a trade."""
    
    close_type: str
    exit_date: date
    exit_price: Decimal = Field(..., ge=0)
    commission: Decimal = Field(default=Decimal("0"), ge=0)
    
    @field_validator("close_type")
    @classmethod
    def validate_close_type(cls, v: str) -> str:
        valid = [
            CloseType.BUY_TO_CLOSE, 
            CloseType.EXPIRE_WORTHLESS, 
            CloseType.ASSIGNED, 
            CloseType.CALLED_AWAY, 
            CloseType.ROLL,
        ]
        if v.upper() not in valid:
            raise ValueError(f"close_type must be one of {valid}")
        return v.upper()


class TradeRoll(BaseSchema):
    """Schema for rolling a trade."""
    
    # Close details for current trade
    exit_price: Decimal = Field(..., ge=0)
    exit_date: date
    close_commission: Decimal = Field(default=Decimal("0"), ge=0)
    
    # New trade details
    new_strike_price: Decimal = Field(..., gt=0)
    new_expiration_date: date
    new_premium_collected: Decimal = Field(..., ge=0)
    new_buying_power_req: Decimal = Field(..., ge=0)
    new_entry_delta: Optional[Decimal] = None
    new_entry_iv: Optional[Decimal] = None
    new_commission: Decimal = Field(default=Decimal("0"), ge=0)
    new_notes: Optional[str] = None


class TradeInDB(TradeBase, TimestampSchema):
    """Trade as stored in database."""
    
    id: UUID
    wheel_cycle_id: UUID
    parent_trade_id: Optional[UUID]
    roll_sequence: int
    status: str
    exit_date: Optional[date]
    exit_price: Optional[Decimal]
    close_type: Optional[str]
    commission_total: Decimal
    pnl_dollars: Optional[Decimal]


class TradeResponse(TradeInDB):
    """Trade response with computed fields."""
    
    # Computed properties
    days_held: int = 0
    dte: int = 0
    premium_return_pct: Optional[Decimal] = None
    bp_return_pct: Optional[Decimal] = None
    daily_return_pct: Optional[Decimal] = None


class TradeWithTransactions(TradeResponse):
    """Trade with nested transactions."""
    
    from app.schemas.transaction import TransactionResponse
    transactions: List["TransactionResponse"] = []