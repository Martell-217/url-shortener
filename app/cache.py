"""Redis: cache-aside для кодов ссылок и фиксированно-оконный rate-limit."""

from __future__ import annotations

from typing import cast

import redis.asyncio as redis

from app.config import settings

_client: redis.Redis | None = None


def get_redis() -> redis.Redis:
    """Ленивая инициализация общего пула подключений к Redis."""
    global _client
    if _client is None:
        _client = redis.from_url(settings.redis_url, decode_responses=True)
    return _client


async def set_redis(client: redis.Redis) -> None:
    """Подменить клиент (используется в тестах с fakeredis)."""
    global _client
    _client = client


def _link_key(code: str) -> str:
    return f"link:{code}"


async def cache_get_url(code: str) -> str | None:
    # decode_responses=True → клиент всегда возвращает str (или None).
    return cast("str | None", await get_redis().get(_link_key(code)))


async def cache_set_url(code: str, url: str) -> None:
    await get_redis().set(_link_key(code), url, ex=settings.cache_ttl_seconds)


async def cache_invalidate(code: str) -> None:
    await get_redis().delete(_link_key(code))


async def rate_limit_ok(identifier: str, limit: int | None = None, window: int = 60) -> bool:
    """Фиксированное окно: не более `limit` запросов на ключ за `window` секунд."""
    limit = limit if limit is not None else settings.rate_limit_per_minute
    key = f"ratelimit:{identifier}"
    client = get_redis()
    current = await client.incr(key)
    if current == 1:
        await client.expire(key, window)
    return current <= limit
