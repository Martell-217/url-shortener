from datetime import date

from sqlalchemy import Date, ForeignKey, Integer
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class DailyStat(Base):
    """Дневной роллап статистики по ссылке."""

    __tablename__ = "daily_stats"

    link_id: Mapped[int] = mapped_column(
        ForeignKey("links.id", ondelete="CASCADE"), primary_key=True
    )
    date: Mapped[date] = mapped_column(Date, primary_key=True)
    clicks: Mapped[int] = mapped_column(Integer, default=0)
    by_device: Mapped[dict] = mapped_column(JSONB, default=dict)
    by_country: Mapped[dict] = mapped_column(JSONB, default=dict)
    by_referrer: Mapped[dict] = mapped_column(JSONB, default=dict)
