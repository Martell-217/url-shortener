"""Celery-приложение, расписание Beat."""

from celery import Celery
from celery.schedules import crontab

from app.config import settings

celery_app = Celery(
    "url_shortener",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=["app.tasks.clicks", "app.tasks.aggregate"],
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    enable_utc=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    beat_schedule={
        "aggregate-daily-stats": {
            "task": "app.tasks.aggregate.aggregate_daily_stats",
            "schedule": crontab(minute=0),  # каждый час
        },
        "purge-expired-links": {
            "task": "app.tasks.aggregate.purge_expired_links",
            "schedule": crontab(minute=15, hour=3),  # каждую ночь
        },
    },
)
