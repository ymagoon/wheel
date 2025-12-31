"""Pydantic schemas for API request/response validation."""

from app.schemas.common import (
    BaseSchema,
    TimestampSchema,
    PaginatedResponse,
    MessageResponse,
    ErrorResponse,
)
from app.schemas.wheel import (
    WheelCycleBase,
    WheelCycleCreate,
    WheelCycleUpdate,
    WheelCycleInDB,
    WheelCycleResponse,
    WheelCycleWithTrades,
)
from app.schemas.trade import (
    TradeBase,
    TradeCreate,
    TradeUpdate,
    TradeClose,
    TradeRoll,
    TradeInDB,
    TradeResponse,
    TradeWithTransactions,
)
from app.schemas.transaction import (
    TransactionBase,
    TransactionCreate,
    TransactionResponse,
)
from app.schemas.aggregates import (
    SummaryStats,
    MonthlyStats,
    MonthlyReport,
    TickerStats,
)

__all__ = [
    # Common
    "BaseSchema",
    "TimestampSchema",
    "PaginatedResponse",
    "MessageResponse",
    "ErrorResponse",
    # Wheel
    "WheelCycleBase",
    "WheelCycleCreate",
    "WheelCycleUpdate",
    "WheelCycleInDB",
    "WheelCycleResponse",
    "WheelCycleWithTrades",
    # Trade
    "TradeBase",
    "TradeCreate",
    "TradeUpdate",
    "TradeClose",
    "TradeRoll",
    "TradeInDB",
    "TradeResponse",
    "TradeWithTransactions",
    # Transaction
    "TransactionBase",
    "TransactionCreate",
    "TransactionResponse",
    # Aggregates
    "SummaryStats",
    "MonthlyStats",
    "MonthlyReport",
    "TickerStats",
]