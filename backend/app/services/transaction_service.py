"""Transaction service for managing broker transactions."""

import uuid
from typing import Optional, List
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Transaction
from app.schemas.transaction import TransactionCreate, TransactionResponse


class TransactionService:
    """Service for transaction operations."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def create(self, data: TransactionCreate) -> Transaction:
        """Create a new transaction."""
        transaction = Transaction(
            trade_id=data.trade_id,
            source_connector=data.source_connector,
            external_id=data.external_id,
            txn_type=data.txn_type,
            txn_date=data.txn_date,
            quantity=data.quantity,
            price_per_contract=data.price_per_contract,
            total_amount=data.total_amount,
            commission=data.commission,
            fees=data.fees,
            description=data.description,
        )
        self.db.add(transaction)
        await self.db.flush()
        return transaction
    
    async def get(self, txn_id: uuid.UUID) -> Optional[Transaction]:
        """Get transaction by ID."""
        result = await self.db.execute(
            select(Transaction).where(Transaction.id == txn_id)
        )
        return result.scalar_one_or_none()
    
    async def list_by_trade(self, trade_id: uuid.UUID) -> List[Transaction]:
        """List all transactions for a trade."""
        result = await self.db.execute(
            select(Transaction)
            .where(Transaction.trade_id == trade_id)
            .order_by(Transaction.txn_date)
        )
        return list(result.scalars().all())
    
    async def exists_by_external_id(
        self, 
        source_connector: str, 
        external_id: str
    ) -> bool:
        """Check if transaction with external ID already exists."""
        result = await self.db.execute(
            select(Transaction.id)
            .where(Transaction.source_connector == source_connector)
            .where(Transaction.external_id == external_id)
            .limit(1)
        )
        return result.scalar_one_or_none() is not None
    
    async def delete(self, txn_id: uuid.UUID) -> bool:
        """Delete a transaction."""
        transaction = await self.get(txn_id)
        if not transaction:
            return False
        
        await self.db.delete(transaction)
        await self.db.flush()
        return True
    
    def to_response(self, transaction: Transaction) -> TransactionResponse:
        """Convert transaction to response schema."""
        return TransactionResponse(
            id=transaction.id,
            trade_id=transaction.trade_id,
            source_connector=transaction.source_connector,
            external_id=transaction.external_id,
            txn_type=transaction.txn_type,
            txn_date=transaction.txn_date,
            quantity=transaction.quantity,
            price_per_contract=transaction.price_per_contract,
            total_amount=transaction.total_amount,
            commission=transaction.commission,
            fees=transaction.fees,
            description=transaction.description,
            created_at=transaction.created_at,
        )