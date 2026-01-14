"""Общие зависимости FastAPI: авторизация по API-ключу, пагинация, rate-limit."""

from __future__ import annotations

from dataclasses import dataclass

from fastapi import Depends, Header, HTTPException, Query, Request, status

from app import cache
from app.config import settings


async def require_api_key(x_api_key: str = Header(...)) -> str:
    """Проверка управляющего API-ключа. Возвращает ключ как идентификатор владельца."""
    if x_api_key != settings.api_key:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid API key")
    return x_api_key


@dataclass
class Pagination:
    limit: int
    offset: int


def pagination(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> Pagination:
    return Pagination(limit=limit, offset=offset)


async def rate_limit(request: Request, api_key: str = Depends(require_api_key)) -> None:
    """Ограничение частоты управляющих запросов на API-ключ."""
    if not await cache.rate_limit_ok(f"api:{api_key}"):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Rate limit exceeded"
        )
