"""Abstract base class for broker connectors."""

from abc import ABC, abstractmethod
from datetime import datetime, date
from typing import List, Optional, Dict, Any
from pydantic import BaseModel


class StandardizedTransaction(BaseModel):
    """Broker-agnostic transaction format that all connectors produce."""
    
    external_id: str
    ticker: str
    transaction_type: str  # SELL_TO_OPEN, BUY_TO_CLOSE, ASSIGNMENT, EXERCISE
    option_type: Optional[str] = None  # PUT, CALL, None for stock
    strike_price: Optional[float] = None
    expiration_date: Optional[date] = None
    transaction_date: datetime
    quantity: int
    price_per_unit: float
    total_amount: float
    commission: float = 0.0
    fees: float = 0.0
    description: str = ""


class StandardizedPosition(BaseModel):
    """Broker-agnostic position format."""
    
    ticker: str
    position_type: str  # SHARES, OPTION
    option_type: Optional[str] = None  # PUT, CALL
    strike_price: Optional[float] = None
    expiration_date: Optional[date] = None
    quantity: int
    average_cost: float
    market_value: float
    unrealized_pnl: float


class BrokerConnector(ABC):
    """
    Abstract base class for all broker connectors.
    
    Implement this interface to add support for a new broker.
    """
    
    @property
    @abstractmethod
    def name(self) -> str:
        """Unique identifier for this connector (e.g., 'schwab', 'fidelity')."""
        pass
    
    @property
    @abstractmethod
    def display_name(self) -> str:
        """Human-readable name (e.g., 'Charles Schwab')."""
        pass
    
    @abstractmethod
    async def is_connected(self) -> bool:
        """Check if connector has valid credentials/tokens."""
        pass
    
    @abstractmethod
    async def connect(self, **kwargs) -> Dict[str, Any]:
        """
        Initiate connection (OAuth flow, API key setup, etc.)
        
        Returns:
            Dict with connection status and any redirect URLs needed
        """
        pass
    
    @abstractmethod
    async def disconnect(self) -> bool:
        """Revoke tokens / clear credentials."""
        pass
    
    @abstractmethod
    async def fetch_transactions(
        self, 
        since: Optional[datetime] = None
    ) -> List[StandardizedTransaction]:
        """
        Fetch transactions from broker, normalized to standard format.
        
        Args:
            since: If provided, only fetch transactions after this datetime
            
        Returns:
            List of standardized transactions
        """
        pass
    
    @abstractmethod
    async def fetch_positions(self) -> List[StandardizedPosition]:
        """
        Fetch current positions, normalized to standard format.
        
        Returns:
            List of standardized positions
        """
        pass
    
    @abstractmethod
    async def get_account_info(self) -> Dict[str, Any]:
        """
        Get account details (balance, buying power, etc.)
        
        Returns:
            Dict with account information
        """
        pass