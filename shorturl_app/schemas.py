from datetime import datetime

from pydantic import BaseModel, HttpUrl


class ShortenRequest(BaseModel):
    url: HttpUrl


class ShortenResponse(BaseModel):
    short_id: str
    short_url: str
    full_url: str


class URLStats(BaseModel):
    short_id: str
    full_url: str
    created_at: datetime
    clicks: int
