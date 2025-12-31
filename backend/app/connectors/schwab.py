"""Schwab connector for Charles Schwab API integration."""

import re
from datetime import datetime, date
from typing import List, Optional, Dict, Any

from app.connectors.base import (
    BrokerConnector, 
    StandardizedTransaction, 
    StandardizedPosition,
)
from app.config import get_settings


class SchwabConnector(BrokerConnector):
    """
    Connector for Charles Schwab API.
    
    Uses OAuth 2.0 for authentication and the Schwab Trader API
    for fetching transactions and positions.
    """
    
    def __init__(self):
        self.settings = get_settings()
        self._client = None
        self._account_id = None
        self._token_data = None
    
    @property
    def name(self) -> str:
        return "schwab"
    
    @property
    def display_name(self) -> str:
        return "Charles Schwab"
    
    async def is_connected(self) -> bool:
        """Check if we have valid tokens."""
        # TODO: Implement token validation
        return self._token_data is not None
    
    async def connect(self, **kwargs) -> Dict[str, Any]:
        """
        Initiate OAuth flow.
        
        Returns auth URL for user to visit.
        """
        if not self.settings.schwab_client_id:
            return {
                "status": "error",
                "message": "Schwab client ID not configured",
            }
        
        # TODO: Implement full OAuth flow using schwab-py
        # For now, return placeholder
        auth_url = (
            f"https://api.schwabapi.com/v1/oauth/authorize"
            f"?client_id={self.settings.schwab_client_id}"
            f"&redirect_uri={self.settings.schwab_redirect_uri}"
            f"&response_type=code"
        )
        
        return {
            "status": "pending",
            "message": "Please visit the authorization URL",
            "auth_url": auth_url,
        }
    
    async def disconnect(self) -> bool:
        """Revoke tokens and clear credentials."""
        self._client = None
        self._token_data = None
        self._account_id = None
        return True
    
    async def fetch_transactions(
        self, 
        since: Optional[datetime] = None
    ) -> List[StandardizedTransaction]:
        """
        Fetch transactions from Schwab API.
        
        Args:
            since: Fetch transactions after this datetime
            
        Returns:
            List of standardized transactions
        """
        if not await self.is_connected():
            return []
        
        # TODO: Implement actual Schwab API call
        # raw_transactions = await self._client.get_transactions(
        #     account_id=self._account_id,
        #     start_date=since
        # )
        # return [self._normalize_transaction(txn) for txn in raw_transactions]
        
        return []
    
    async def fetch_positions(self) -> List[StandardizedPosition]:
        """Fetch current positions from Schwab."""
        if not await self.is_connected():
            return []
        
        # TODO: Implement actual Schwab API call
        return []
    
    async def get_account_info(self) -> Dict[str, Any]:
        """Get Schwab account details."""
        if not await self.is_connected():
            return {"error": "Not connected"}
        
        # TODO: Implement actual Schwab API call
        return {
            "account_id": self._account_id,
            "type": "schwab",
        }
    
    def _normalize_transaction(self, schwab_txn: Dict[str, Any]) -> StandardizedTransaction:
        """
        Map Schwab's transaction format to our standard format.
        
        Args:
            schwab_txn: Raw transaction from Schwab API
            
        Returns:
            StandardizedTransaction
        """
        return StandardizedTransaction(
            external_id=schwab_txn.get("transactionId", ""),
            ticker=self._extract_ticker(schwab_txn),
            transaction_type=self._map_transaction_type(schwab_txn),
            option_type=self._extract_option_type(schwab_txn),
            strike_price=self._extract_strike(schwab_txn),
            expiration_date=self._extract_expiration(schwab_txn),
            transaction_date=datetime.fromisoformat(schwab_txn.get("transactionDate", "")),
            quantity=abs(schwab_txn.get("quantity", 0)),
            price_per_unit=abs(schwab_txn.get("price", 0)),
            total_amount=schwab_txn.get("netAmount", 0),
            commission=schwab_txn.get("commission", 0),
            fees=schwab_txn.get("fees", 0),
            description=schwab_txn.get("description", ""),
        )
    
    def _map_transaction_type(self, schwab_txn: Dict[str, Any]) -> str:
        """Map Schwab transaction types to our standard types."""
        txn_type = schwab_txn.get("type", "")
        instruction = schwab_txn.get("instruction", "")
        
        mapping = {
            ("TRADE", "SELL_TO_OPEN"): "SELL_TO_OPEN",
            ("TRADE", "BUY_TO_CLOSE"): "BUY_TO_CLOSE",
            ("TRADE", "BUY_TO_OPEN"): "BUY_TO_OPEN",
            ("TRADE", "SELL_TO_CLOSE"): "SELL_TO_CLOSE",
        }
        
        result = mapping.get((txn_type, instruction))
        if result:
            return result
        
        if "ASSIGN" in txn_type.upper():
            return "ASSIGNMENT"
        if "EXERC" in txn_type.upper():
            return "EXERCISE"
        
        return "UNKNOWN"
    
    def _extract_ticker(self, schwab_txn: Dict[str, Any]) -> str:
        """Extract underlying ticker from transaction."""
        instrument = schwab_txn.get("instrument", {})
        return instrument.get("underlyingSymbol", instrument.get("symbol", "UNKNOWN"))
    
    def _extract_option_type(self, schwab_txn: Dict[str, Any]) -> Optional[str]:
        """Extract option type (PUT/CALL) from transaction."""
        instrument = schwab_txn.get("instrument", {})
        option_type = instrument.get("putCall", instrument.get("optionType"))
        if option_type:
            return option_type.upper()
        return None
    
    def _extract_strike(self, schwab_txn: Dict[str, Any]) -> Optional[float]:
        """Extract strike price from transaction."""
        instrument = schwab_txn.get("instrument", {})
        return instrument.get("strikePrice")
    
    def _extract_expiration(self, schwab_txn: Dict[str, Any]) -> Optional[date]:
        """Extract expiration date from transaction."""
        instrument = schwab_txn.get("instrument", {})
        exp_str = instrument.get("expirationDate")
        if exp_str:
            try:
                return datetime.fromisoformat(exp_str).date()
            except ValueError:
                pass
        return None