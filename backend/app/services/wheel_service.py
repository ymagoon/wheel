"""Wheel Cycle service for business logic."""

import uuid
from datetime import date
from decimal import Decimal
from typing import Optional, List
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import WheelCycle, WheelCycleStatus, Trade, TradeStatus
from app.schemas.wheel import WheelCycleCreate, WheelCycleUpdate, WheelCycleResponse, WheelCycleWithTrades


class WheelService:
    """Service for wheel cycle operations."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def create(self, data: WheelCycleCreate) -> WheelCycle:
        """Create a new wheel cycle."""
        wheel = WheelCycle(
            ticker=data.ticker.upper(),
            notes=data.notes,
            status=WheelCycleStatus.OPEN,
        )
        self.db.add(wheel)
        await self.db.flush()
        return wheel
    
    async def get(self, wheel_id: uuid.UUID) -> Optional[WheelCycle]:
        """Get wheel cycle by ID."""
        result = await self.db.execute(
            select(WheelCycle).where(WheelCycle.id == wheel_id)
        )
        return result.scalar_one_or_none()
    
    async def get_with_trades(self, wheel_id: uuid.UUID) -> Optional[WheelCycle]:
        """Get wheel cycle with all trades loaded."""
        result = await self.db.execute(
            select(WheelCycle)
            .options(selectinload(WheelCycle.trades))
            .where(WheelCycle.id == wheel_id)
        )
        return result.scalar_one_or_none()
    
    async def list_all(
        self,
        status: Optional[str] = None,
        ticker: Optional[str] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> List[WheelCycle]:
        """List wheel cycles with optional filters."""
        query = select(WheelCycle).options(selectinload(WheelCycle.trades))
        
        if status:
            query = query.where(WheelCycle.status == status)
        if ticker:
            query = query.where(WheelCycle.ticker == ticker.upper())
        
        query = query.order_by(WheelCycle.first_entry_date.desc().nullslast())
        query = query.limit(limit).offset(offset)
        
        result = await self.db.execute(query)
        return list(result.scalars().all())
    
    async def update(self, wheel_id: uuid.UUID, data: WheelCycleUpdate) -> Optional[WheelCycle]:
        """Update wheel cycle."""
        wheel = await self.get(wheel_id)
        if not wheel:
            return None
        
        if data.notes is not None:
            wheel.notes = data.notes
        if data.status is not None:
            wheel.status = data.status
        
        await self.db.flush()
        return wheel
    
    async def delete(self, wheel_id: uuid.UUID) -> bool:
        """Delete wheel cycle and all related trades."""
        wheel = await self.get(wheel_id)
        if not wheel:
            return False
        
        await self.db.delete(wheel)
        await self.db.flush()
        return True
    
    async def close(self, wheel_id: uuid.UUID) -> Optional[WheelCycle]:
        """Manually close a wheel cycle."""
        wheel = await self.get_with_trades(wheel_id)
        if not wheel:
            return None
        
        # Check all trades are closed
        open_trades = [t for t in wheel.trades if t.status == TradeStatus.OPEN]
        if open_trades:
            raise ValueError(f"Cannot close wheel with {len(open_trades)} open trades")
        
        wheel.status = WheelCycleStatus.CLOSED
        
        # Set last exit date if not set
        if not wheel.last_exit_date and wheel.trades:
            exit_dates = [t.exit_date for t in wheel.trades if t.exit_date]
            if exit_dates:
                wheel.last_exit_date = max(exit_dates)
        
        await self.db.flush()
        return wheel
    
    async def update_aggregates(self, wheel_id: uuid.UUID) -> Optional[WheelCycle]:
        """Recalculate denormalized aggregates from trades."""
        wheel = await self.get_with_trades(wheel_id)
        if not wheel:
            return None
        
        trades = wheel.trades
        
        if not trades:
            wheel.total_premium_collected = Decimal("0")
            wheel.total_pnl = Decimal("0")
            wheel.total_bp_used = Decimal("0")
            wheel.total_commission = Decimal("0")
            wheel.first_entry_date = None
            wheel.last_exit_date = None
        else:
            wheel.total_premium_collected = sum(t.premium_collected for t in trades)
            wheel.total_pnl = sum(t.pnl_dollars or Decimal("0") for t in trades)
            wheel.total_bp_used = max(t.buying_power_req for t in trades)
            wheel.total_commission = sum(t.commission_total for t in trades)
            wheel.first_entry_date = min(t.entry_date for t in trades)
            
            exit_dates = [t.exit_date for t in trades if t.exit_date]
            open_trades = [t for t in trades if t.status == TradeStatus.OPEN]
            
            if exit_dates and not open_trades:
                wheel.last_exit_date = max(exit_dates)
            else:
                wheel.last_exit_date = None
        
        await self.db.flush()
        return wheel
    
    async def find_open_wheel_for_ticker(self, ticker: str) -> Optional[WheelCycle]:
        """Find an open wheel cycle for a given ticker."""
        result = await self.db.execute(
            select(WheelCycle)
            .where(WheelCycle.ticker == ticker.upper())
            .where(WheelCycle.status.in_([WheelCycleStatus.OPEN, WheelCycleStatus.ASSIGNED]))
            .order_by(WheelCycle.created_at.desc())
            .limit(1)
        )
        return result.scalar_one_or_none()
    
    def to_response(self, wheel: WheelCycle) -> WheelCycleResponse:
        """Convert wheel cycle to response schema with computed fields."""
        trades = wheel.trades if hasattr(wheel, 'trades') and wheel.trades else []
        
        # Get most recent trade info
        current_trade = None
        if trades:
            open_trades = [t for t in trades if t.status == TradeStatus.OPEN]
            current_trade = open_trades[0] if open_trades else trades[-1]
        
        # Calculate aggregates
        premium_return_pct = None
        bp_return_pct = None
        daily_return_pct = None
        
        if wheel.total_premium_collected > 0:
            exit_cost = sum(t.exit_price or Decimal("0") for t in trades)
            premium_return_pct = ((wheel.total_premium_collected - exit_cost) / wheel.total_premium_collected) * 100
        
        if wheel.total_bp_used > 0 and wheel.total_pnl:
            bp_return_pct = (wheel.total_pnl / wheel.total_bp_used) * 100
        
        days = wheel.total_days_held
        if premium_return_pct and days and days > 0:
            daily_return_pct = premium_return_pct / days
        
        num_rolls = len(trades) - 1 if trades else 0
        
        return WheelCycleResponse(
            id=wheel.id,
            ticker=wheel.ticker,
            status=wheel.status,
            notes=wheel.notes,
            total_premium_collected=wheel.total_premium_collected,
            total_pnl=wheel.total_pnl,
            total_bp_used=wheel.total_bp_used,
            total_commission=wheel.total_commission,
            first_entry_date=wheel.first_entry_date,
            last_exit_date=wheel.last_exit_date,
            created_at=wheel.created_at,
            updated_at=wheel.updated_at,
            total_days_held=wheel.total_days_held,
            premium_return_pct=premium_return_pct,
            bp_return_pct=bp_return_pct,
            daily_return_pct=daily_return_pct,
            current_trade_type=current_trade.trade_type if current_trade else None,
            current_strike=current_trade.strike_price if current_trade else None,
            current_expiration=current_trade.expiration_date if current_trade else None,
            current_dte=current_trade.dte if current_trade else None,
            num_rolls=num_rolls,
        )