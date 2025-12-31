"""Trade API routes."""

from typing import Optional, List
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.services.trade_service import TradeService
from app.schemas.trade import (
    TradeCreate,
    TradeUpdate,
    TradeClose,
    TradeRoll,
    TradeResponse,
    TradeWithTransactions,
)
from app.schemas.common import MessageResponse

router = APIRouter()


@router.get("", response_model=List[TradeResponse])
async def list_trades(
    status: Optional[str] = Query(None, description="Filter by status (OPEN/CLOSED)"),
    ticker: Optional[str] = Query(None, description="Filter by ticker"),
    limit: int = Query(100, le=500),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
):
    """List all trades with optional filters."""
    service = TradeService(db)
    trades = await service.list_all(
        status=status,
        ticker=ticker,
        limit=limit,
        offset=offset,
    )
    return [service.to_response(t) for t in trades]


@router.post("", response_model=TradeResponse, status_code=201)
async def create_trade(
    data: TradeCreate,
    db: AsyncSession = Depends(get_db),
):
    """
    Create a new trade.
    
    If wheel_cycle_id is not provided, a new wheel cycle will be created.
    """
    service = TradeService(db)
    trade = await service.create(data)
    return service.to_response(trade)


@router.get("/{trade_id}", response_model=TradeWithTransactions)
async def get_trade(
    trade_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Get a trade with all its transactions."""
    service = TradeService(db)
    trade = await service.get_with_transactions(trade_id)
    if not trade:
        raise HTTPException(status_code=404, detail="Trade not found")
    
    response = service.to_response(trade)
    return TradeWithTransactions(
        **response.model_dump(),
        transactions=[],  # TODO: Add transaction serialization
    )


@router.put("/{trade_id}", response_model=TradeResponse)
async def update_trade(
    trade_id: UUID,
    data: TradeUpdate,
    db: AsyncSession = Depends(get_db),
):
    """Update a trade."""
    service = TradeService(db)
    trade = await service.update(trade_id, data)
    if not trade:
        raise HTTPException(status_code=404, detail="Trade not found")
    return service.to_response(trade)


@router.delete("/{trade_id}", response_model=MessageResponse)
async def delete_trade(
    trade_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Delete a trade."""
    service = TradeService(db)
    deleted = await service.delete(trade_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Trade not found")
    return MessageResponse(message="Trade deleted successfully")


@router.post("/{trade_id}/close", response_model=TradeResponse)
async def close_trade(
    trade_id: UUID,
    data: TradeClose,
    db: AsyncSession = Depends(get_db),
):
    """Close a trade."""
    service = TradeService(db)
    try:
        trade = await service.close(trade_id, data)
        if not trade:
            raise HTTPException(status_code=404, detail="Trade not found")
        return service.to_response(trade)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/{trade_id}/roll", response_model=dict)
async def roll_trade(
    trade_id: UUID,
    data: TradeRoll,
    db: AsyncSession = Depends(get_db),
):
    """
    Roll a trade: close the current trade and create a new linked trade.
    
    Returns both the closed trade and the new trade.
    """
    service = TradeService(db)
    try:
        closed_trade, new_trade = await service.roll(trade_id, data)
        return {
            "closed_trade": service.to_response(closed_trade),
            "new_trade": service.to_response(new_trade),
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))