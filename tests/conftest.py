"""Shared fixtures: test database (Postgres), fakeredis, ASGI client, eager Celery."""

from collections.abc import AsyncIterator

import pytest_asyncio
from fakeredis import aioredis as fake_aioredis
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app import cache
from app.config import settings
from app.db import Base, get_session
from app.main import app
from app.tasks.celery_app import celery_app

# Celery tasks run synchronously in tests (no broker required).
celery_app.conf.task_always_eager = True
celery_app.conf.task_eager_propagates = True

API_HEADERS = {"X-API-Key": settings.api_key}

# Dedicated test engine with NullPool: connections are never reused across
# event loops, which avoids "attached to a different loop" errors under the
# function-scoped loop that pytest-asyncio creates per test.
test_engine = create_async_engine(settings.database_url_async, poolclass=NullPool)
TestSessionLocal = async_sessionmaker(test_engine, expire_on_commit=False)


async def _override_get_session() -> AsyncIterator:
    async with TestSessionLocal() as session:
        yield session


app.dependency_overrides[get_session] = _override_get_session


@pytest_asyncio.fixture(autouse=True)
async def _database() -> AsyncIterator[None]:
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with test_engine.begin() as conn:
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
