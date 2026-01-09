"""Подключение к БД: async-движок для API и sync-движок для Celery-задач."""

from collections.abc import AsyncGenerator

from sqlalchemy import create_engine
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import settings


class Base(DeclarativeBase):
    """Базовый класс для ORM-моделей."""


# Async — используется FastAPI-эндпоинтами.
async_engine = create_async_engine(settings.database_url_async, pool_pre_ping=True, future=True)
AsyncSessionLocal = async_sessionmaker(async_engine, expire_on_commit=False, class_=AsyncSession)

# Sync — используется Celery-воркером (Celery-задачи синхронны).
sync_engine = create_engine(settings.database_url_sync, pool_pre_ping=True, future=True)
SyncSessionLocal = sessionmaker(sync_engine, expire_on_commit=False, class_=Session)


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI-зависимость: выдаёт async-сессию на время запроса."""
    async with AsyncSessionLocal() as session:
        yield session
