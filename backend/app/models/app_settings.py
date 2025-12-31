"""Application settings model."""

from datetime import datetime
from decimal import Decimal
from sqlalchemy import Integer, DateTime, Numeric, CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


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