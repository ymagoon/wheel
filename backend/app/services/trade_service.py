"""Trade service for business logic."""

import uuid
from datetime import date
from decimal import Decimal
from typing import Optional, List, Tuple
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import (
    Trade, TradeStatus, TradeType, TradeName, CloseType,
    WheelCycle, WheelCycleStatus,
    Transaction, TransactionType,
)
from app.schemas.trade import TradeCreate, TradeUpdate, TradeClose, TradeRoll, TradeResponse
from app.services.wheel_service import WheelService


class TradeService:
    """Service for trade operations."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.wheel_service = WheelService(db)
    
    async def create(self, data: TradeCreate) -> Trade:
        """Create a new trade, optionally creating a new wheel cycle."""
        
        # Get or create wheel cycle
        if data.wheel_cycle_id:
            wheel = await self.wheel_service.get(data.wheel_cycle_id)
            if not wheel:
                raise ValueError(f"Wheel cycle {data.wheel_cycle_id} not found")
        else:
            # Create new wheel cycle
            from app.schemas.wheel import WheelCycleCreate
            wheel = await self.wheel_service.create(
                WheelCycleCreate(ticker=data.ticker)
            )
        
        # Calculate break-even price
        break_even = self._calculate_break_even(
            trade_type=data.trade_type,
            strike_price=data.strike_price,
            premium_per_contract=data.premium_collected / data.num_contracts / 100,
        )
        
        trade = Trade(
            wheel_cycle_id=wheel.id,
            ticker=data.ticker.upper(),
            trade_type=data.trade_type.upper(),
            trade_action=data.trade_action.upper(),
            trade_name=data.trade_name.upper(),
            num_contracts=data.num_contracts,
            strike_price=data.strike_price,
            expiration_date=data.expiration_date,
            entry_date=data.entry_date,
            entry_delta=data.entry_delta,
            entry_iv=data.entry_iv,
            premium_collected=data.premium_collected,
            buying_power_req=data.buying_power_req,
            break_even_price=break_even,
            commission_total=data.commission_total,
            notes=data.notes,
            status=TradeStatus.OPEN,
        )
        
        self.db.add(trade)
        await self.db.flush()
        
        # Update wheel aggregates
        await self.wheel_service.update_aggregates(wheel.id)
        
        return trade
    
    async def get(self, trade_id: uuid.UUID) -> Optional[Trade]:
        """Get trade by ID."""
        result = await self.db.execute(
            select(Trade).where(Trade.id == trade_id)
        )
        return result.scalar_one_or_none()
    
    async def get_with_transactions(self, trade_id: uuid.UUID) -> Optional[Trade]:
        """Get trade with transactions loaded."""
        result = await self.db.execute(
            select(Trade)
            .options(selectinload(Trade.transactions))
            .where(Trade.id == trade_id)
        )
        return result.scalar_one_or_none()
    
    async def list_by_wheel(self, wheel_id: uuid.UUID) -> List[Trade]:
        """List all trades for a wheel cycle."""
        result = await self.db.execute(
            select(Trade)
            .where(Trade.wheel_cycle_id == wheel_id)
            .order_by(Trade.entry_date)
        )
        return list(result.scalars().all())
    
    async def list_all(
        self,
        status: Optional[str] = None,
        ticker: Optional[str] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> List[Trade]:
        """List trades with optional filters."""
        query = select(Trade)
        
        if status:
            query = query.where(Trade.status == status)
        if ticker:
            query = query.where(Trade.ticker == ticker.upper())
        
        query = query.order_by(Trade.entry_date.desc())
        query = query.limit(limit).offset(offset)
        
        result = await self.db.execute(query)
        return list(result.scalars().all())
    
    async def update(self, trade_id: uuid.UUID, data: TradeUpdate) -> Optional[Trade]:
        """Update trade fields."""
        trade = await self.get(trade_id)
        if not trade:
            return None
        
        if data.entry_delta is not None:
            trade.entry_delta = data.entry_delta
        if data.entry_iv is not None:
            trade.entry_iv = data.entry_iv
        if data.notes is not None:
            trade.notes = data.notes
        if data.commission_total is not None:
            trade.commission_total = data.commission_total
        
        await self.db.flush()
        await self.wheel_service.update_aggregates(trade.wheel_cycle_id)
        
        return trade
    
    async def delete(self, trade_id: uuid.UUID) -> bool:
        """Delete a trade."""
        trade = await self.get(trade_id)
        if not trade:
            return False
        
        wheel_id = trade.wheel_cycle_id
        await self.db.delete(trade)
        await self.db.flush()
        
        # Update wheel aggregates
        await self.wheel_service.update_aggregates(wheel_id)
        
        return True
    
    async def close(self, trade_id: uuid.UUID, data: TradeClose) -> Optional[Trade]:
        """Close a trade."""
        trade = await self.get(trade_id)
        if not trade:
            return None
        
        if trade.status == TradeStatus.CLOSED:
            raise ValueError("Trade is already closed")
        
        trade.exit_date = data.exit_date
        trade.exit_price = data.exit_price
        trade.close_type = data.close_type
        trade.commission_total += data.commission
        trade.status = TradeStatus.CLOSED
        
        # Calculate P/L
        trade.pnl_dollars = self._calculate_pnl(trade)
        
        await self.db.flush()
        
        # Update wheel status if assigned
        if data.close_type == CloseType.ASSIGNED:
            wheel = await self.wheel_service.get(trade.wheel_cycle_id)
            if wheel:
                wheel.status = WheelCycleStatus.ASSIGNED
        elif data.close_type == CloseType.CALLED_AWAY:
            wheel = await self.wheel_service.get(trade.wheel_cycle_id)
            if wheel:
                wheel.status = WheelCycleStatus.CLOSED
                wheel.last_exit_date = data.exit_date
        
        # Update wheel aggregates
        await self.wheel_service.update_aggregates(trade.wheel_cycle_id)
        
        return trade
    
    async def roll(self, trade_id: uuid.UUID, data: TradeRoll) -> Tuple[Trade, Trade]:
        """Roll a trade: close current and create new linked trade."""
        trade = await self.get(trade_id)
        if not trade:
            raise ValueError(f"Trade {trade_id} not found")
        
        if trade.status == TradeStatus.CLOSED:
            raise ValueError("Cannot roll a closed trade")
        
        # Close current trade
        close_data = TradeClose(
            close_type=CloseType.ROLL,
            exit_date=data.exit_date,
            exit_price=data.exit_price,
            commission=data.close_commission,
        )
        closed_trade = await self.close(trade_id, close_data)
        
        # Create new trade
        new_trade_data = TradeCreate(
            wheel_cycle_id=trade.wheel_cycle_id,
            ticker=trade.ticker,
            trade_type=trade.trade_type,
            trade_action=trade.trade_action,
            trade_name=trade.trade_name,
            num_contracts=trade.num_contracts,
            strike_price=data.new_strike_price,
            expiration_date=data.new_expiration_date,
            entry_date=data.exit_date,  # New trade starts when old one closes
            entry_delta=data.new_entry_delta,
            entry_iv=data.new_entry_iv,
            premium_collected=data.new_premium_collected,
            buying_power_req=data.new_buying_power_req,
            commission_total=data.new_commission,
            notes=data.new_notes,
        )
        
        new_trade = await self.create(new_trade_data)
        
        # Link to parent
        new_trade.parent_trade_id = trade_id
        new_trade.roll_sequence = closed_trade.roll_sequence + 1
        
        await self.db.flush()
        
        return closed_trade, new_trade
    
    def _calculate_break_even(
        self,
        trade_type: str,
        strike_price: Decimal,
        premium_per_contract: Decimal,
    ) -> Decimal:
        """Calculate break-even price."""
        if trade_type.upper() == TradeType.PUT:
            return strike_price - premium_per_contract
        else:  # CALL
            return strike_price + premium_per_contract
    
    def _calculate_pnl(self, trade: Trade) -> Decimal:
        """Calculate realized P/L for a closed trade."""
        gross_pnl = trade.premium_collected - (trade.exit_price or Decimal("0"))
        net_pnl = gross_pnl - trade.commission_total
        return net_pnl
    
    def to_response(self, trade: Trade) -> TradeResponse:
        """Convert trade to response schema with computed fields."""
        return TradeResponse(
            id=trade.id,
            wheel_cycle_id=trade.wheel_cycle_id,
            parent_trade_id=trade.parent_trade_id,
            roll_sequence=trade.roll_sequence,
            ticker=trade.ticker,
            trade_type=trade.trade_type,
            trade_action=trade.trade_action,
            trade_name=trade.trade_name,
            num_contracts=trade.num_contracts,
            strike_price=trade.strike_price,
            expiration_date=trade.expiration_date,
            entry_date=trade.entry_date,
            entry_delta=trade.entry_delta,
            entry_iv=trade.entry_iv,
            premium_collected=trade.premium_collected,
            buying_power_req=trade.buying_power_req,
            break_even_price=trade.break_even_price,
            exit_date=trade.exit_date,
            exit_price=trade.exit_price,
            close_type=trade.close_type,
            commission_total=trade.commission_total,
            pnl_dollars=trade.pnl_dollars,
            status=trade.status,
            notes=trade.notes,
            created_at=trade.created_at,
            updated_at=trade.updated_at,
            days_held=trade.days_held,
            dte=trade.dte,
            premium_return_pct=trade.premium_return_pct,
            bp_return_pct=trade.bp_return_pct,
            daily_return_pct=trade.daily_return_pct,
        )