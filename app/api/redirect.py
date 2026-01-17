"""Публичный редирект по короткому коду + неблокирующий учёт клика."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.logging import get_logger
from app.services import links as links_service
from app.tasks.clicks import record_click

router = APIRouter(tags=["redirect"])
log = get_logger(__name__)


@router.get("/{code}")
async def redirect(
    code: str,
    request: Request,
    session: AsyncSession = Depends(get_session),
) -> RedirectResponse:
    url = await links_service.resolve_code(session, code)
    if url is None:
        # 404 отдаём через RedirectResponse-исключение нельзя — используем JSON 404.
        from fastapi import HTTPException, status

        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Link not found")

    client_host = request.client.host if request.client else None
    payload = {
        "code": code,
        "referrer": request.headers.get("referer"),
        "user_agent": request.headers.get("user-agent"),
        "ip": request.headers.get("x-forwarded-for", client_host),
    }
    # Учёт клика не блокирует редирект — отправляем в очередь Celery.
    try:
        record_click.delay(payload)
    except Exception as exc:  # брокер недоступен — не ломаем редирект
        log.warning("click_enqueue_failed", error=str(exc), code=code)

    return RedirectResponse(url=url, status_code=307)
