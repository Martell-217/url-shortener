"""Управляющие эндпоинты для ссылок (требуют API-ключ)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import Pagination, pagination, rate_limit, require_api_key
from app.config import settings
from app.db import get_session
from app.models import Link
from app.schemas import LinkCreate, LinkOut, LinkStatsOut, LinkUpdate, PaginatedLinks
from app.services import links as links_service
from app.services import stats as stats_service

router = APIRouter(prefix="/links", tags=["links"])


def to_link_out(link: Link) -> LinkOut:
    return LinkOut(
        id=link.id,
        code=link.code,
        original_url=link.original_url,
        short_url=f"{settings.base_url}/{link.code}",
        is_active=link.is_active,
        created_at=link.created_at,
        expires_at=link.expires_at,
    )


@router.post("", response_model=LinkOut, status_code=status.HTTP_201_CREATED)
async def create_link(
    data: LinkCreate,
    _: None = Depends(rate_limit),
    api_key: str = Depends(require_api_key),
    session: AsyncSession = Depends(get_session),
) -> LinkOut:
    try:
        link = await links_service.create_link(session, data, owner_key=api_key)
    except links_service.AliasTaken:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Alias already taken"
        ) from None
    return to_link_out(link)


@router.get("", response_model=PaginatedLinks)
async def list_links(
    page: Pagination = Depends(pagination),
    api_key: str = Depends(require_api_key),
    session: AsyncSession = Depends(get_session),
) -> PaginatedLinks:
    items, total = await links_service.list_links(session, api_key, page.limit, page.offset)
    return PaginatedLinks(
        items=[to_link_out(link) for link in items],
        total=total,
        limit=page.limit,
        offset=page.offset,
    )


async def _get_owned_link(session: AsyncSession, link_id: int, api_key: str) -> Link:
    link = await links_service.get_link(session, link_id, api_key)
    if link is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Link not found")
    return link


@router.get("/{link_id}", response_model=LinkOut)
async def get_link(
    link_id: int,
    api_key: str = Depends(require_api_key),
    session: AsyncSession = Depends(get_session),
) -> LinkOut:
    link = await _get_owned_link(session, link_id, api_key)
    return to_link_out(link)


@router.patch("/{link_id}", response_model=LinkOut)
async def update_link(
    link_id: int,
    data: LinkUpdate,
    api_key: str = Depends(require_api_key),
    session: AsyncSession = Depends(get_session),
) -> LinkOut:
    link = await links_service.update_link(session, link_id, api_key, data)
    if link is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Link not found")
    return to_link_out(link)


@router.delete("/{link_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_link(
    link_id: int,
    api_key: str = Depends(require_api_key),
    session: AsyncSession = Depends(get_session),
) -> None:
    deleted = await links_service.delete_link(session, link_id, api_key)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Link not found")


@router.get("/{link_id}/stats", response_model=LinkStatsOut)
async def link_stats(
    link_id: int,
    api_key: str = Depends(require_api_key),
    session: AsyncSession = Depends(get_session),
) -> LinkStatsOut:
    link = await _get_owned_link(session, link_id, api_key)
    return await stats_service.get_link_stats(session, link)
