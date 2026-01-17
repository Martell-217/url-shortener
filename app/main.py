"""Точка входа FastAPI-приложения."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from prometheus_fastapi_instrumentator import Instrumentator

from app import cache
from app.api import health, links, redirect
from app.config import settings
from app.logging import configure_logging, get_logger

configure_logging()
log = get_logger("app")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    log.info("startup", app=settings.app_name, env=settings.environment)
    yield
    await cache.get_redis().aclose()
    log.info("shutdown")


app = FastAPI(title=settings.app_name, version="0.1.0", lifespan=lifespan)

# Метрики Prometheus на /metrics.
Instrumentator().instrument(app).expose(app, endpoint="/metrics")

# Управляющие и служебные маршруты — до catch-all редиректа.
app.include_router(links.router)
app.include_router(health.router)
# Редирект по короткому коду — catch-all, регистрируется последним.
app.include_router(redirect.router)
