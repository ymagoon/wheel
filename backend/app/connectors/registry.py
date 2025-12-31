"""Connector registry for managing available broker connectors."""

from typing import Dict, Type, List

from app.connectors.base import BrokerConnector


class ConnectorRegistry:
    """Central registry of available broker connectors."""
    
    _connectors: Dict[str, Type[BrokerConnector]] = {}
    
    @classmethod
    def register(cls, connector_class: Type[BrokerConnector]) -> None:
        """
        Register a connector class.
        
        Args:
            connector_class: The connector class to register
        """
        # Create temporary instance to get the name
        instance = connector_class()
        cls._connectors[instance.name] = connector_class
    
    @classmethod
    def get(cls, name: str) -> BrokerConnector:
        """
        Get connector instance by name.
        
        Args:
            name: The connector name (e.g., 'schwab', 'manual')
            
        Returns:
            New instance of the connector
            
        Raises:
            ValueError: If connector not found
        """
        if name not in cls._connectors:
            raise ValueError(f"Unknown connector: {name}")
        return cls._connectors[name]()
    
    @classmethod
    def list_available(cls) -> List[Dict[str, str]]:
        """
        List all registered connectors.
        
        Returns:
            List of dicts with connector name and display_name
        """
        return [
            {"name": c().name, "display_name": c().display_name}
            for c in cls._connectors.values()
        ]
    
    @classmethod
    def is_registered(cls, name: str) -> bool:
        """Check if a connector is registered."""
        return name in cls._connectors