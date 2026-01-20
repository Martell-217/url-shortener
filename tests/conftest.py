"""Общие фикстуры: тестовая БД (Postgres), fakeredis, ASGI-клиент, eager-Celery."""

from collections.abc import AsyncIterator

import pytest_asyncio
from fakeredis import aioredis as fake_aioredis
from httpx import ASGITransport, AsyncClient

from app import cache
from app.config import settings
from app.db import Base, async_engine
from app.main import app
from app.tasks.celery_app import celery_app

# В тестах задачи Celery выполняются синхронно (без брокера).
celery_app.conf.task_always_eager = True
celery_app.conf.task_eager_propagates = True

API_HEADERS = {"X-API-Key": settings.api_key}


@pytest_asyncio.fixture(autouse=True)
async def _database() -> AsyncIterator[None]:
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture(autouse=True)
async def _redis() -> AsyncIterator[None]:
    client = fake_aioredis.FakeRedis(decode_responses=True)
    await cache.set_redis(client)
    yield
    await client.aclose()


@pytest_asyncio.fixture
async def client() -> AsyncIterator[AsyncClient]:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c
