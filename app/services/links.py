"""Бизнес-логика управления ссылками и резолвинга кодов."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app import cache
from app.config import settings
from app.models import Link
from app.schemas import LinkCreate, LinkUpdate
from app.services.codes import generate_code

_MAX_CODE_ATTEMPTS = 5


class AliasTaken(Exception):
    """Запрошенный alias уже занят."""


async def create_link(session: AsyncSession, data: LinkCreate, owner_key: str | None) -> Link:
    original = str(data.original_url)

    if data.alias:
        link = Link(
            code=data.alias,
            original_url=original,
            owner_key=owner_key,
            expires_at=data.expires_at,
        )
        session.add(link)
        try:
            await session.commit()
        except IntegrityError as exc:
            await session.rollback()
            raise AliasTaken(data.alias) from exc
        await session.refresh(link)
        return link

    # Автогенерация уникального кода с несколькими попытками на случай коллизии.
    for _ in range(_MAX_CODE_ATTEMPTS):
        link = Link(
            code=generate_code(settings.code_length),
            original_url=original,
            owner_key=owner_key,
            expires_at=data.expires_at,
        )
        session.add(link)
        try:
            await session.commit()
        except IntegrityError:
            await session.rollback()
            continue
        await session.refresh(link)
        return link

    raise RuntimeError("Не удалось сгенерировать уникальный код")


async def list_links(
    session: AsyncSession, owner_key: str | None, limit: int, offset: int
) -> tuple[list[Link], int]:
    base = select(Link).where(Link.owner_key == owner_key)
    total = await session.scalar(select(func.count()).select_from(base.subquery()))
    result = await session.scalars(
        base.order_by(Link.created_at.desc()).limit(limit).offset(offset)
    )
    return list(result), int(total or 0)


async def get_link(session: AsyncSession, link_id: int, owner_key: str | None) -> Link | None:
    return await session.scalar(select(Link).where(Link.id == link_id, Link.owner_key == owner_key))


async def update_link(
    session: AsyncSession, link_id: int, owner_key: str | None, data: LinkUpdate
) -> Link | None:
    link = await get_link(session, link_id, owner_key)
    if link is None:
        return None
    if data.is_active is not None:
        link.is_active = data.is_active
    if data.expires_at is not None:
        link.expires_at = data.expires_at
    await session.commit()
    await session.refresh(link)
    await cache.cache_invalidate(link.code)
    return link


async def delete_link(session: AsyncSession, link_id: int, owner_key: str | None) -> bool:
    link = await get_link(session, link_id, owner_key)
    if link is None:
        return False
    await cache.cache_invalidate(link.code)
    await session.delete(link)
    await session.commit()
    return True


async def resolve_code(session: AsyncSession, code: str) -> str | None:
    """Вернуть оригинальный URL по коду (cache-aside), либо None."""
    cached = await cache.cache_get_url(code)
    if cached is not None:
        return cached

    link = await session.scalar(select(Link).where(Link.code == code))
    if link is None or not link.is_active:
        return None
    if link.expires_at is not None and link.expires_at <= datetime.now(UTC):
        return None

    await cache.cache_set_url(code, link.original_url)
    return link.original_url
