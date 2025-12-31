"""Sync service for coordinating broker synchronization."""

import uuid
from datetime import datetime
from typing import Optional, Dict, Any, List
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import ConnectorConfig, SyncLog, SyncLogStatus
from app.connectors.base import BrokerConnector
from app.connectors.registry import ConnectorRegistry
from app.services.ingestion_service import IngestionService


class SyncService:
    """Service for managing broker synchronization."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.ingestion_service = IngestionService(db)
    
    async def sync_connector(
        self, 
        connector_name: str,
        full_sync: bool = False
    ) -> Dict[str, Any]:
        """
        Sync transactions from a broker connector.
        
        Args:
            connector_name: Name of the connector to sync
            full_sync: If True, fetch all transactions; else incremental
            
        Returns:
            Dict with sync results
        """
        
        # Get connector
        try:
            connector = ConnectorRegistry.get(connector_name)
        except ValueError as e:
            return {"status": "error", "message": str(e)}
        
        # Check if connected
        if not await connector.is_connected():
            return {"status": "error", "message": f"{connector_name} is not connected"}
        
        # Create sync log
        sync_log = SyncLog(
            connector_name=connector_name,
            sync_type="FULL" if full_sync else "INCREMENTAL",
            started_at=datetime.utcnow(),
            status=SyncLogStatus.RUNNING,
        )
        self.db.add(sync_log)
        await self.db.flush()
        
        try:
            # Get last sync time for incremental
            since = None
            if not full_sync:
                config = await self._get_connector_config(connector_name)
                if config and config.last_sync_at:
                    since = config.last_sync_at
            
            # Fetch transactions
            transactions = await connector.fetch_transactions(since=since)
            
            # Process each transaction
            results = {
                "success": 0,
                "duplicate": 0,
                "unmatched": 0,
                "error": 0,
            }
            
            for txn in transactions:
                result = await self.ingestion_service.ingest(txn, connector_name)
                results[result["status"]] = results.get(result["status"], 0) + 1
            
            # Update sync log
            sync_log.status = SyncLogStatus.SUCCESS
            sync_log.completed_at = datetime.utcnow()
            sync_log.records_processed = len(transactions)
            
            # Update connector config
            await self._update_last_sync(connector_name)
            
            await self.db.flush()
            
            return {
                "status": "success",
                "sync_id": str(sync_log.id),
                "records_processed": len(transactions),
                "results": results,
            }
            
        except Exception as e:
            sync_log.status = SyncLogStatus.FAILED
            sync_log.completed_at = datetime.utcnow()
            sync_log.error_message = str(e)
            await self.db.flush()
            
            return {
                "status": "error",
                "sync_id": str(sync_log.id),
                "message": str(e),
            }
    
    async def get_sync_logs(
        self, 
        connector_name: Optional[str] = None,
        limit: int = 50
    ) -> List[SyncLog]:
        """Get recent sync logs."""
        query = select(SyncLog).order_by(SyncLog.started_at.desc()).limit(limit)
        
        if connector_name:
            query = query.where(SyncLog.connector_name == connector_name)
        
        result = await self.db.execute(query)
        return list(result.scalars().all())
    
    async def _get_connector_config(self, connector_name: str) -> Optional[ConnectorConfig]:
        """Get connector configuration."""
        result = await self.db.execute(
            select(ConnectorConfig).where(ConnectorConfig.connector_name == connector_name)
        )
        return result.scalar_one_or_none()
    
    async def _update_last_sync(self, connector_name: str) -> None:
        """Update last sync timestamp for connector."""
        config = await self._get_connector_config(connector_name)
        if config:
            config.last_sync_at = datetime.utcnow()
        else:
            config = ConnectorConfig(
                connector_name=connector_name,
                is_active=True,
                last_sync_at=datetime.utcnow(),
            )
            self.db.add(config)
        await self.db.flush()