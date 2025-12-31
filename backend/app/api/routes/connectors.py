"""Connector API routes (Schwab, Manual, etc.)."""

from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel

from app.api.deps import get_db
from app.models import ConnectorConfig

router = APIRouter()


class ConnectorInfo(BaseModel):
    """Connector information response."""
    name: str
    display_name: str
    is_active: bool
    last_sync_at: str | None


class ConnectorStatus(BaseModel):
    """Connector status response."""
    name: str
    connected: bool
    last_sync_at: str | None
    message: str | None


# Available connectors (hardcoded for now, will use registry later)
AVAILABLE_CONNECTORS = {
    "schwab": "Charles Schwab",
    "manual": "Manual Entry",
}


@router.get("", response_model=List[ConnectorInfo])
async def list_connectors(
    db: AsyncSession = Depends(get_db),
):
    """List all available connectors and their status."""
    
    # Get saved configs
    result = await db.execute(select(ConnectorConfig))
    configs = {c.connector_name: c for c in result.scalars().all()}
    
    connectors = []
    for name, display_name in AVAILABLE_CONNECTORS.items():
        config = configs.get(name)
        connectors.append(ConnectorInfo(
            name=name,
            display_name=display_name,
            is_active=config.is_active if config else False,
            last_sync_at=config.last_sync_at.isoformat() if config and config.last_sync_at else None,
        ))
    
    return connectors


@router.get("/{connector_name}/status", response_model=ConnectorStatus)
async def get_connector_status(
    connector_name: str,
    db: AsyncSession = Depends(get_db),
):
    """Get status of a specific connector."""
    
    if connector_name not in AVAILABLE_CONNECTORS:
        raise HTTPException(status_code=404, detail=f"Connector '{connector_name}' not found")
    
    result = await db.execute(
        select(ConnectorConfig).where(ConnectorConfig.connector_name == connector_name)
    )
    config = result.scalar_one_or_none()
    
    if connector_name == "manual":
        return ConnectorStatus(
            name=connector_name,
            connected=True,
            last_sync_at=None,
            message="Manual entry is always available",
        )
    
    if not config or not config.is_active:
        return ConnectorStatus(
            name=connector_name,
            connected=False,
            last_sync_at=None,
            message="Not connected",
        )
    
    return ConnectorStatus(
        name=connector_name,
        connected=True,
        last_sync_at=config.last_sync_at.isoformat() if config.last_sync_at else None,
        message="Connected",
    )


@router.post("/{connector_name}/connect")
async def connect_connector(
    connector_name: str,
    db: AsyncSession = Depends(get_db),
):
    """
    Initiate connection to a connector.
    
    For OAuth connectors (Schwab), returns the authorization URL.
    """
    
    if connector_name not in AVAILABLE_CONNECTORS:
        raise HTTPException(status_code=404, detail=f"Connector '{connector_name}' not found")
    
    if connector_name == "manual":
        return {"status": "connected", "message": "Manual entry is always available"}
    
    if connector_name == "schwab":
        # TODO: Implement Schwab OAuth flow
        # For now, return placeholder
        return {
            "status": "pending",
            "message": "Schwab OAuth not yet implemented",
            "auth_url": None,
        }
    
    raise HTTPException(status_code=501, detail=f"Connector '{connector_name}' not implemented")


@router.post("/{connector_name}/disconnect")
async def disconnect_connector(
    connector_name: str,
    db: AsyncSession = Depends(get_db),
):
    """Disconnect a connector and revoke tokens."""
    
    if connector_name not in AVAILABLE_CONNECTORS:
        raise HTTPException(status_code=404, detail=f"Connector '{connector_name}' not found")
    
    if connector_name == "manual":
        raise HTTPException(status_code=400, detail="Cannot disconnect manual entry")
    
    result = await db.execute(
        select(ConnectorConfig).where(ConnectorConfig.connector_name == connector_name)
    )
    config = result.scalar_one_or_none()
    
    if config:
        config.is_active = False
        config.credentials = None
        await db.flush()
    
    return {"status": "disconnected", "message": f"{connector_name} disconnected"}


@router.post("/{connector_name}/sync")
async def trigger_sync(
    connector_name: str,
    db: AsyncSession = Depends(get_db),
):
    """Trigger a manual sync for a connector."""
    
    if connector_name not in AVAILABLE_CONNECTORS:
        raise HTTPException(status_code=404, detail=f"Connector '{connector_name}' not found")
    
    if connector_name == "manual":
        raise HTTPException(status_code=400, detail="Manual entry does not support sync")
    
    # TODO: Implement actual sync
    return {
        "status": "pending",
        "message": f"Sync for {connector_name} not yet implemented",
    }