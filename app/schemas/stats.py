from datetime import date

from pydantic import BaseModel


class DailyStatOut(BaseModel):
    date: date
    clicks: int
    by_device: dict[str, int]
    by_country: dict[str, int]
    by_referrer: dict[str, int]


class LinkStatsOut(BaseModel):
    link_id: int
    code: str
    total_clicks: int
    daily: list[DailyStatOut]
    top_referrers: dict[str, int]
    by_device: dict[str, int]
    by_country: dict[str, int]
