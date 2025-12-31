"""FastAPI dependency injection."""

from typing import AsyncGenerator, Annotated
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import async_session_maker
from app.services.wheel_service import WheelService
from app.services.trade_service import TradeService


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Provide database session."""
    async with async_session_maker() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


# Type aliases for dependency injection
DbSession = Annotated[AsyncSession, Depends(get_db)]


def get_wheel_service(db: DbSession) -> WheelService:
    """Provide wheel service."""
    return WheelService(db)


def get_trade_service(db: DbSession) -> TradeService:
    """Provide trade service."""
    return TradeService(db)