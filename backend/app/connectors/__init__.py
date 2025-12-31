"""Broker connectors for data synchronization."""

from app.connectors.base import BrokerConnector, StandardizedTransaction, StandardizedPosition
from app.connectors.registry import ConnectorRegistry
from app.connectors.manual import ManualConnector
from app.connectors.schwab import SchwabConnector

# Register available connectors
ConnectorRegistry.register(ManualConnector)
ConnectorRegistry.register(SchwabConnector)

__all__ = [
    "BrokerConnector",
    "StandardizedTransaction",
    "StandardizedPosition",
    "ConnectorRegistry",
    "ManualConnector",
    "SchwabConnector",
]