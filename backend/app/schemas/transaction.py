"""Pydantic schemas for Transactions."""

from datetime import datetime
from decimal import Decimal
from typing import Optional
from uuid import UUID
from pydantic import Field, field_validator

from app.schemas.common import BaseSchema
from app.models.transaction import TransactionType


class TransactionBase(BaseSchema):
    """Base transaction fields."""
    
    txn_type: str
    txn_date: datetime
    quantity: int = Field(..., gt=0)
    price_per_contract: Decimal = Field(..., ge=0)
    total_amount: Decimal
    commission: Decimal = Field(default=Decimal("0"), ge=0)
    fees: Decimal = Field(default=Decimal("0"), ge=0)
    description: Optional[str] = None
    
    @field_validator("txn_type")
    @classmethod
    def validate_txn_type(cls, v: str) -> str:
        valid = [
            TransactionType.SELL_TO_OPEN,
            TransactionType.BUY_TO_CLOSE,
            TransactionType.BUY_TO_OPEN,
            TransactionType.SELL_TO_CLOSE,
            TransactionType.ASSIGNMENT,
            TransactionType.EXERCISE,
        ]
        if v.upper() not in valid:
            raise ValueError(f"txn_type must be one of {valid}")
        return v.upper()


class TransactionCreate(TransactionBase):
    """Schema for creating a transaction."""
    
    trade_id: UUID
    source_connector: str = "manual"
    external_id: Optional[str] = None


class TransactionResponse(TransactionBase):
    """Transaction response."""
    
    id: UUID
    trade_id: UUID
    source_connector: str
    external_id: Optional[str]
    created_at: datetime