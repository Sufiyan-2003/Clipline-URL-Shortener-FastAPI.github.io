from datetime import datetime
from pydantic import BaseModel, Field, HttpUrl, field_validator

class CreateURL(BaseModel):
    original_url: HttpUrl
    custom_alias: str | None = Field(default=None, min_length=3, max_length=40, pattern=r"^[A-Za-z0-9_-]+$")
    expires_at: datetime | None = None
    @field_validator("original_url")
    @classmethod
    def http_only(cls, url):
        if url.scheme not in {"http", "https"}: raise ValueError("Only HTTP and HTTPS URLs are allowed")
        return url
    @field_validator("expires_at")
    @classmethod
    def future_only(cls, value):
        if value and value.tzinfo is None: raise ValueError("Expiration must include a timezone (e.g. 2026-12-31T23:59:00Z)")
        if value and value <= datetime.now(value.tzinfo): raise ValueError("Expiration must be in the future")
        return value

class URLRecord(BaseModel):
    id: str
    short_code: str
    original_url: str
    created_at: datetime
    expires_at: datetime | None = None
    custom_alias: str | None = None
    click_count: int = 0
    last_clicked_at: datetime | None = None
    clicks: list[dict] = Field(default_factory=list, exclude=True)
