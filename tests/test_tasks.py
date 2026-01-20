from datetime import UTC, datetime, timedelta

from sqlalchemy import select

from app.db import SyncSessionLocal
from app.models import ClickEvent, DailyStat, Link
from app.tasks.aggregate import aggregate_for_date, purge_expired_links


def test_aggregate_for_date_rolls_up_clicks():
    today = datetime.now(UTC).date()
    with SyncSessionLocal() as session:
        link = Link(code="agg1", original_url="https://example.com", owner_key="k")
        session.add(link)
        session.commit()
        session.refresh(link)

        for device in ("mobile", "mobile", "desktop"):
            session.add(
                ClickEvent(link_id=link.id, device=device, country="US", referrer="https://ref.com")
            )
        session.commit()

        updated = aggregate_for_date(session, today)
        assert updated == 1

        stat = session.get(DailyStat, (link.id, today))
        assert stat is not None
        assert stat.clicks == 3
        assert stat.by_device["mobile"] == 2
        assert stat.by_device["desktop"] == 1
        assert stat.by_country["US"] == 3


def test_aggregate_is_idempotent():
    today = datetime.now(UTC).date()
    with SyncSessionLocal() as session:
        link = Link(code="agg2", original_url="https://example.com")
        session.add(link)
        session.commit()
        session.refresh(link)
        session.add(ClickEvent(link_id=link.id, device="desktop"))
        session.commit()

        aggregate_for_date(session, today)
        aggregate_for_date(session, today)

        stat = session.get(DailyStat, (link.id, today))
        assert stat.clicks == 1  # повторный запуск не задваивает


def test_purge_expired_links():
    past = datetime.now(UTC) - timedelta(days=1)
    with SyncSessionLocal() as session:
        session.add(Link(code="exp1", original_url="https://example.com", expires_at=past))
        session.commit()

    purged = purge_expired_links()
    assert purged == 1

    with SyncSessionLocal() as session:
        link = session.scalar(select(Link).where(Link.code == "exp1"))
        assert link is not None
        assert link.is_active is False
