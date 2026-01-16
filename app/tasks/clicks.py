"""Celery-задача записи события клика (синхронная сессия)."""

from __future__ import annotations

from typing import Any

from sqlalchemy import select

from app.db import SyncSessionLocal
from app.logging import get_logger
from app.models import ClickEvent, Link
from app.services.useragent import parse_user_agent
from app.tasks.celery_app import celery_app

log = get_logger(__name__)


@celery_app.task(name="app.tasks.clicks.record_click", max_retries=3, default_retry_delay=10)
def record_click(payload: dict[str, Any]) -> None:
    """Записать сырое событие перехода по коду ссылки."""
    code = payload.get("code")
    if not code:
        return

    with SyncSessionLocal() as session:
        link = session.scalar(select(Link).where(Link.code == code))
        if link is None:
            log.warning("click_for_unknown_code", code=code)
            return

        ua = parse_user_agent(payload.get("user_agent"))
        event = ClickEvent(
            link_id=link.id,
            referrer=payload.get("referrer"),
            user_agent=payload.get("user_agent"),
            ip=payload.get("ip"),
            device=ua["device"],
            browser=ua["browser"],
            os=ua["os"],
            country=payload.get("country"),
        )
        session.add(event)
        session.commit()
