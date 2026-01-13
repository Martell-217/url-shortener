"""Чтение агрегированной статистики по ссылке из дневных роллапов."""

from __future__ import annotations

from collections import Counter

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import DailyStat, Link
from app.schemas import DailyStatOut, LinkStatsOut


def _merge(counter: Counter[str], data: dict[str, int] | None) -> None:
    if data:
        counter.update(data)


async def get_link_stats(session: AsyncSession, link: Link) -> LinkStatsOut:
    rows = await session.scalars(
        select(DailyStat).where(DailyStat.link_id == link.id).order_by(DailyStat.date.asc())
    )
    stats = list(rows)

    total = 0
    referrers: Counter[str] = Counter()
    devices: Counter[str] = Counter()
    countries: Counter[str] = Counter()
    daily: list[DailyStatOut] = []

    for s in stats:
        total += s.clicks
        _merge(referrers, s.by_referrer)
        _merge(devices, s.by_device)
        _merge(countries, s.by_country)
        daily.append(
            DailyStatOut(
                date=s.date,
                clicks=s.clicks,
                by_device=dict(s.by_device or {}),
                by_country=dict(s.by_country or {}),
                by_referrer=dict(s.by_referrer or {}),
            )
        )

    return LinkStatsOut(
        link_id=link.id,
        code=link.code,
        total_clicks=total,
        daily=daily,
        top_referrers=dict(referrers.most_common(10)),
        by_device=dict(devices),
        by_country=dict(countries),
    )
