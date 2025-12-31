"""Transaction ingestion service for processing broker data."""

import uuid
from datetime import date
from decimal import Decimal
from typing import Optional, Dict, Any
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import (
    Trade, TradeStatus, TradeType, TradeName,
    WheelCycle, WheelCycleStatus,
    Transaction,
)
from app.connectors.base import StandardizedTransaction
from app.services.wheel_service import WheelService
from app.services.trade_service import TradeService
from app.services.transaction_service import TransactionService
from app.schemas.wheel import WheelCycleCreate
from app.schemas.trade import TradeCreate


class IngestionResult:
    """Result of ingesting a transaction."""
    SUCCESS = "success"
    DUPLICATE = "duplicate"
    UNMATCHED = "unmatched"
    ERROR = "error"


class IngestionService:
    """
    Service for ingesting transactions from any source.
    
    All transactions (Schwab, manual, future brokers) flow through
    this single pipeline for consistent processing.
    """
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.wheel_service = WheelService(db)
        self.trade_service = TradeService(db)
        self.transaction_service = TransactionService(db)
    
    async def ingest(
        self, 
        txn: StandardizedTransaction, 
        source: str
    ) -> Dict[str, Any]:
        """
        Ingest a standardized transaction from any source.
        Auto-creates wheels and trades as needed.
        
        Returns:
            Dict with status, action taken, and relevant IDs
        """
        
        # 1. Check for duplicate
        if txn.external_id:
            exists = await self.transaction_service.exists_by_external_id(
                source, txn.external_id
            )
            if exists:
                return {
                    "status": IngestionResult.DUPLICATE,
                    "action": "skipped",
                    "message": f"Transaction {txn.external_id} already exists",
                }
        
        # 2. Try to match to existing open trade
        trade = await self._find_matching_trade(txn)
        
        # 3. If no trade found and this is an opening transaction, auto-create
        if not trade and txn.transaction_type == "SELL_TO_OPEN":
            trade = await self._auto_create_trade(txn, source)
        
        # 4. If still no trade (closing txn with no open trade)
        if not trade:
            return {
                "status": IngestionResult.UNMATCHED,
                "action": "skipped",
                "message": "No matching trade found for closing transaction",
                "transaction": txn.model_dump(),
            }
        
        # 5. Create transaction record
        from app.schemas.transaction import TransactionCreate
        txn_create = TransactionCreate(
            trade_id=trade.id,
            source_connector=source,
            external_id=txn.external_id,
            txn_type=txn.transaction_type,
            txn_date=txn.transaction_date,
            quantity=txn.quantity,
            price_per_contract=Decimal(str(txn.price_per_unit)),
            total_amount=Decimal(str(txn.total_amount)),
            commission=Decimal(str(txn.commission)),
            fees=Decimal(str(txn.fees)),
            description=txn.description,
        )
        transaction = await self.transaction_service.create(txn_create)
        
        # 6. Process closing transactions
        if txn.transaction_type in ["BUY_TO_CLOSE", "ASSIGNMENT", "EXERCISE"]:
            await self._process_trade_close(trade, txn)
        
        # 7. Update wheel aggregates
        await self.wheel_service.update_aggregates(trade.wheel_cycle_id)
        
        return {
            "status": IngestionResult.SUCCESS,
            "action": "created",
            "trade_id": str(trade.id),
            "transaction_id": str(transaction.id),
            "wheel_cycle_id": str(trade.wheel_cycle_id),
        }
    
    async def _find_matching_trade(
        self, 
        txn: StandardizedTransaction
    ) -> Optional[Trade]:
        """Find existing open trade matching the transaction."""
        
        if not txn.option_type or not txn.strike_price or not txn.expiration_date:
            return None
        
        result = await self.db.execute(
            select(Trade)
            .where(and_(
                Trade.ticker == txn.ticker.upper(),
                Trade.trade_type == txn.option_type.upper(),
                Trade.strike_price == Decimal(str(txn.strike_price)),
                Trade.expiration_date == txn.expiration_date,
                Trade.status == TradeStatus.OPEN,
            ))
            .limit(1)
        )
        return result.scalar_one_or_none()
    
    async def _auto_create_trade(
        self, 
        txn: StandardizedTransaction,
        source: str
    ) -> Trade:
        """Auto-create wheel and trade for a new opening transaction."""
        
        # Find or create wheel cycle
        wheel = await self.wheel_service.find_open_wheel_for_ticker(txn.ticker)
        
        if not wheel:
            wheel = await self.wheel_service.create(
                WheelCycleCreate(ticker=txn.ticker.upper())
            )
        
        # Determine trade name
        trade_name = self._determine_trade_name(wheel, txn)
        
        # Calculate buying power (estimate: strike * 100 * contracts for puts)
        bp_estimate = Decimal(str(txn.strike_price or 0)) * 100 * txn.quantity
        
        # Create trade
        trade_data = TradeCreate(
            wheel_cycle_id=wheel.id,
            ticker=txn.ticker.upper(),
            trade_type=txn.option_type.upper() if txn.option_type else "PUT",
            trade_action="SELL",
            trade_name=trade_name,
            num_contracts=txn.quantity,
            strike_price=Decimal(str(txn.strike_price or 0)),
            expiration_date=txn.expiration_date or date.today(),
            entry_date=txn.transaction_date.date(),
            premium_collected=Decimal(str(abs(txn.total_amount))),
            buying_power_req=bp_estimate,
            commission_total=Decimal(str(txn.commission + txn.fees)),
        )
        
        return await self.trade_service.create(trade_data)
    
    def _determine_trade_name(
        self, 
        wheel: WheelCycle, 
        txn: StandardizedTransaction
    ) -> str:
        """Determine trade name based on wheel state and option type."""
        
        if txn.option_type and txn.option_type.upper() == "PUT":
            return TradeName.CSP
        elif txn.option_type and txn.option_type.upper() == "CALL":
            if wheel.status == WheelCycleStatus.ASSIGNED:
                return TradeName.COVERED_CALL
            return TradeName.NAKED_CALL
        return TradeName.CSP
    
    async def _process_trade_close(
        self, 
        trade: Trade, 
        txn: StandardizedTransaction
    ) -> None:
        """Process a closing transaction."""
        
        from app.schemas.trade import TradeClose
        from app.models.trade import CloseType
        
        # Map transaction type to close type
        close_type_map = {
            "BUY_TO_CLOSE": CloseType.BUY_TO_CLOSE,
            "ASSIGNMENT": CloseType.ASSIGNED,
            "EXERCISE": CloseType.ASSIGNED,
        }
        close_type = close_type_map.get(txn.transaction_type, CloseType.BUY_TO_CLOSE)
        
        close_data = TradeClose(
            close_type=close_type,
            exit_date=txn.transaction_date.date(),
            exit_price=Decimal(str(abs(txn.total_amount))),
            commission=Decimal(str(txn.commission + txn.fees)),
        )
        
        await self.trade_service.close(trade.id, close_data)