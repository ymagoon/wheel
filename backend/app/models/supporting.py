"""Supporting models: Position, ConnectorConfig, SyncLog, AppSettings."""

import uuid
from datetime import datetime, date
from decimal import Decimal
from typing import Optional, Dict, Any
from sqlalchemy import String, DateTime, Date, Numeric, Text, Integer, Boolean, CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.dialects.postgresql import UUID, JSONB

from app.models.base import Base, UUIDMixin, TimestampMixin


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


class ConnectorConfig(Base, UUIDMixin, TimestampMixin):
    """
    Configuration and credentials for broker connectors.
    
    Stores OAuth tokens, API keys, and connector-specific settings.
    """
    
    __tablename__ = "connector_configs"
    
    connector_name: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    
    # Encrypted credentials (OAuth tokens, API keys)
    credentials: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONB, nullable=True)
    
    # Sync state
    last_sync_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    sync_cursor: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    
    # Connector-specific configuration
    config: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONB, nullable=True)


class SyncLog(Base, UUIDMixin):
    """
    Log of sync operations for audit and debugging.
    """
    
    __tablename__ = "sync_logs"
    
    connector_name: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    sync_type: Mapped[str] = mapped_column(String(20), nullable=False)  # FULL, INCREMENTAL
    
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    
    status: Mapped[str] = mapped_column(String(20), nullable=False)  # RUNNING, SUCCESS, FAILED
    records_processed: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=datetime.utcnow,
        nullable=False,
    )


class AppSettings(Base):
    """
    Application-wide settings.
    
    Single-row table (enforced by check constraint).
    """
    
    __tablename__ = "app_settings"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    
    # Capital allocation for ROC calculations
    allocated_capital: Mapped[Decimal] = mapped_column(
        Numeric(14, 2),
        nullable=False,
        default=Decimal("0"),
    )
    
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False,
    )
    
    __table_args__ = (
        CheckConstraint("id = 1", name="single_row_constraint"),
    )