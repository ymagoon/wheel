"""Application settings API routes."""

from decimal import Decimal
from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, Field

from app.api.deps import get_db
from app.models import AppSettings

router = APIRouter()


class SettingsResponse(BaseModel):
    """Application settings response."""
    allocated_capital: Decimal
    updated_at: str


class SettingsUpdate(BaseModel):
    """Settings update request."""
    allocated_capital: Decimal = Field(..., ge=0)


@router.get("", response_model=SettingsResponse)
async def get_settings(
    db: AsyncSession = Depends(get_db),
):
    """Get application settings."""
    
    result = await db.execute(select(AppSettings))
    settings = result.scalar_one_or_none()
    
    if not settings:
        # Create default settings if not exists
        settings = AppSettings(id=1, allocated_capital=Decimal("0"))
        db.add(settings)
        await db.flush()
    
    return SettingsResponse(
        allocated_capital=settings.allocated_capital,
        updated_at=settings.updated_at.isoformat(),
    )


@router.put("", response_model=SettingsResponse)
async def update_settings(
    data: SettingsUpdate,
    db: AsyncSession = Depends(get_db),
):
    """Update application settings."""
    
    result = await db.execute(select(AppSettings))
    settings = result.scalar_one_or_none()
    
    if not settings:
        settings = AppSettings(id=1, allocated_capital=data.allocated_capital)
        db.add(settings)
    else:
        settings.allocated_capital = data.allocated_capital
    
    await db.flush()
    await db.refresh(settings)
    
    return SettingsResponse(
        allocated_capital=settings.allocated_capital,
        updated_at=settings.updated_at.isoformat(),
    )