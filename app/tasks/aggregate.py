"""Beat-задачи: агрегация дневной статистики и очистка протухших ссылок."""

from __future__ import annotations

from collections import Counter, defaultdict
from datetime import UTC, date, datetime, time, timedelta

import redis
from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.config import settings
from app.db import SyncSessionLocal
from app.logging import get_logger
from app.models import ClickEvent, DailyStat, Link
from app.tasks.celery_app import celery_app

log = get_logger(__name__)


def aggregate_for_date(session: Session, day: date) -> int:
    """Пересчитать дневные роллапы по всем ссылкам за указанную дату. Идемпотентно."""
    start = datetime.combine(day, time.min, tzinfo=UTC)
    end = start + timedelta(days=1)

    events = session.scalars(select(ClickEvent).where(ClickEvent.ts >= start, ClickEvent.ts < end))

    clicks: dict[int, int] = defaultdict(int)
    devices: dict[int, Counter[str]] = defaultdict(Counter)
    countries: dict[int, Counter[str]] = defaultdict(Counter)
    referrers: dict[int, Counter[str]] = defaultdict(Counter)

    for e in events:
        clicks[e.link_id] += 1
        devices[e.link_id][e.device or "unknown"] += 1
        countries[e.link_id][e.country or "unknown"] += 1
        referrers[e.link_id][e.referrer or "direct"] += 1

    for link_id, count in clicks.items():
        stmt = insert(DailyStat).values(
            link_id=link_id,
            date=day,
            clicks=count,
            by_device=dict(devices[link_id]),
            by_country=dict(countries[link_id]),
            by_referrer=dict(referrers[link_id]),
        )
        stmt = stmt.on_conflict_do_update(
            index_elements=["link_id", "date"],
            set_={
                "clicks": stmt.excluded.clicks,
                "by_device": stmt.excluded.by_device,
                "by_country": stmt.excluded.by_country,
                "by_referrer": stmt.excluded.by_referrer,
            },
        )
        session.execute(stmt)

    session.commit()
    return len(clicks)


@celery_app.task(name="app.tasks.aggregate.aggregate_daily_stats")
def aggregate_daily_stats() -> int:
    """Свернуть сырые клики за сегодня и вчера в дневные роллапы."""
    today = datetime.now(UTC).date()
    with SyncSessionLocal() as session:
        updated = aggregate_for_date(session, today)
        updated += aggregate_for_date(session, today - timedelta(days=1))
    log.info("daily_stats_aggregated", links=updated)
    return updated


@celery_app.task(name="app.tasks.aggregate.purge_expired_links")
def purge_expired_links() -> int:
    """Деактивировать протухшие ссылки и удалить их из кеша."""
    now = datetime.now(UTC)
    with SyncSessionLocal() as session:
        expired_codes = list(
            session.scalars(
                select(Link.code).where(
                    Link.is_active.is_(True),
                    Link.expires_at.is_not(None),
                    Link.expires_at <= now,
                )
            )
        )
        if not expired_codes:
            return 0
        session.execute(update(Link).where(Link.code.in_(expired_codes)).values(is_active=False))
        session.commit()

    client = redis.from_url(settings.redis_url, decode_responses=True)
    if expired_codes:
        client.delete(*[f"link:{c}" for c in expired_codes])
    log.info("expired_links_purged", count=len(expired_codes))
    return len(expired_codes)
