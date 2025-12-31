"""Connector configuration model."""

from datetime import datetime
from typing import Optional, Dict, Any
from sqlalchemy import String, DateTime, Boolean
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.dialects.postgresql import JSONB

from app.models.base import Base, UUIDMixin, TimestampMixin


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