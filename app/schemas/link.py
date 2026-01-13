from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class LinkCreate(BaseModel):
    original_url: HttpUrl
    alias: str | None = Field(
        default=None, min_length=3, max_length=32, pattern=r"^[A-Za-z0-9_-]+$"
    )
    expires_at: datetime | None = None


class LinkUpdate(BaseModel):
    is_active: bool | None = None
    expires_at: datetime | None = None


class LinkOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    original_url: str
    short_url: str
    is_active: bool
    created_at: datetime
    expires_at: datetime | None


class PaginatedLinks(BaseModel):
    items: list[LinkOut]
    total: int
    limit: int
    offset: int
