"""Manual connector for manual data entry and CSV imports."""

import uuid
from datetime import datetime
from typing import List, Optional, Dict, Any

from app.connectors.base import (
    BrokerConnector, 
    StandardizedTransaction, 
    StandardizedPosition,
)


class ManualConnector(BrokerConnector):
    """
    Connector for manual data entry and CSV imports.
    
    Always 'connected' - doesn't require authentication.
    Doesn't support fetch operations (data is pushed, not pulled).
    """
    
    @property
    def name(self) -> str:
        return "manual"
    
    @property
    def display_name(self) -> str:
        return "Manual Entry"
    
    async def is_connected(self) -> bool:
        """Manual connector is always available."""
        return True
    
    async def connect(self, **kwargs) -> Dict[str, Any]:
        """No connection needed for manual entry."""
        return {
            "status": "connected",
            "message": "Manual entry is always available",
        }
    
    async def disconnect(self) -> bool:
        """Cannot disconnect manual entry."""
        return False
    
    async def fetch_transactions(
        self, 
        since: Optional[datetime] = None
    ) -> List[StandardizedTransaction]:
        """
        Manual connector doesn't fetch - it receives pushes.
        
        Returns empty list.
        """
        return []
    
    async def fetch_positions(self) -> List[StandardizedPosition]:
        """
        Manual connector doesn't fetch positions.
        
        Returns empty list.
        """
        return []
    
    async def get_account_info(self) -> Dict[str, Any]:
        """No account info for manual entry."""
        return {
            "type": "manual",
            "message": "Manual entry - no account linked",
        }
    
    def create_transaction(self, data: Dict[str, Any]) -> StandardizedTransaction:
        """
        Create a standardized transaction from manual entry data.
        
        Args:
            data: Dict with transaction fields from manual entry form
            
        Returns:
            StandardizedTransaction ready for ingestion
        """
        return StandardizedTransaction(
            external_id=f"manual_{uuid.uuid4()}",
            ticker=data["ticker"],
            transaction_type=data["transaction_type"],
            option_type=data.get("option_type"),
            strike_price=data.get("strike_price"),
            expiration_date=data.get("expiration_date"),
            transaction_date=data.get("transaction_date", datetime.utcnow()),
            quantity=data["quantity"],
            price_per_unit=data["price_per_unit"],
            total_amount=data["total_amount"],
            commission=data.get("commission", 0),
            fees=data.get("fees", 0),
            description=data.get("description", "Manual entry"),
        )