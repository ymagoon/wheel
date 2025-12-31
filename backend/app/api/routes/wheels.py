"""Wheel cycle API routes."""

from typing import Optional, List
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.services.wheel_service import WheelService
from app.services.trade_service import TradeService
from app.schemas.wheel import (
    WheelCycleCreate,
    WheelCycleUpdate,
    WheelCycleResponse,
    WheelCycleWithTrades,
)
from app.schemas.trade import TradeCreate, TradeResponse
from app.schemas.common import MessageResponse

router = APIRouter()


@router.get("", response_model=List[WheelCycleResponse])
async def list_wheels(
    status: Optional[str] = Query(None, description="Filter by status"),
    ticker: Optional[str] = Query(None, description="Filter by ticker"),
    limit: int = Query(100, le=500),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
):
    """List all wheel cycles with optional filters."""
    service = WheelService(db)
    wheels = await service.list_all(
        status=status,
        ticker=ticker,
        limit=limit,
        offset=offset,
    )
    return [service.to_response(w) for w in wheels]


@router.post("", response_model=WheelCycleResponse, status_code=201)
async def create_wheel(
    data: WheelCycleCreate,
    db: AsyncSession = Depends(get_db),
):
    """Create a new wheel cycle."""
    service = WheelService(db)
    wheel = await service.create(data)
    return service.to_response(wheel)


@router.get("/{wheel_id}", response_model=WheelCycleWithTrades)
async def get_wheel(
    wheel_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Get a wheel cycle with all its trades."""
    service = WheelService(db)
    trade_service = TradeService(db)
    
    wheel = await service.get_with_trades(wheel_id)
    if not wheel:
        raise HTTPException(status_code=404, detail="Wheel cycle not found")
    
    response = service.to_response(wheel)
    trades = [trade_service.to_response(t) for t in wheel.trades]
    
    return WheelCycleWithTrades(
        **response.model_dump(),
        trades=trades,
    )


@router.put("/{wheel_id}", response_model=WheelCycleResponse)
async def update_wheel(
    wheel_id: UUID,
    data: WheelCycleUpdate,
    db: AsyncSession = Depends(get_db),
):
    """Update a wheel cycle."""
    service = WheelService(db)
    wheel = await service.update(wheel_id, data)
    if not wheel:
        raise HTTPException(status_code=404, detail="Wheel cycle not found")
    return service.to_response(wheel)


@router.delete("/{wheel_id}", response_model=MessageResponse)
async def delete_wheel(
    wheel_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Delete a wheel cycle and all its trades."""
    service = WheelService(db)
    deleted = await service.delete(wheel_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Wheel cycle not found")
    return MessageResponse(message="Wheel cycle deleted successfully")


@router.post("/{wheel_id}/close", response_model=WheelCycleResponse)
async def close_wheel(
    wheel_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Manually close a wheel cycle."""
    service = WheelService(db)
    try:
        wheel = await service.close(wheel_id)
        if not wheel:
            raise HTTPException(status_code=404, detail="Wheel cycle not found")
        return service.to_response(wheel)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/{wheel_id}/trades", response_model=TradeResponse, status_code=201)
async def add_trade_to_wheel(
    wheel_id: UUID,
    data: TradeCreate,
    db: AsyncSession = Depends(get_db),
):
    """Add a new trade to an existing wheel cycle."""
    wheel_service = WheelService(db)
    trade_service = TradeService(db)
    
    wheel = await wheel_service.get(wheel_id)
    if not wheel:
        raise HTTPException(status_code=404, detail="Wheel cycle not found")
    
    # Override wheel_cycle_id with the path parameter
    data.wheel_cycle_id = wheel_id
    
    trade = await trade_service.create(data)
    return trade_service.to_response(trade)