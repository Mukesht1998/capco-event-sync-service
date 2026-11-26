from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class NormalizedEvent(BaseModel):
    source: Literal["crm", "calendar"]
    source_id: str

    title: str | None = None

    meeting_date: date | None = None
    start_at: datetime | None = None
    end_at: datetime | None = None

    client_name: str | None = None
    client_company: str | None = None
    relationship_owner: str | None = None

    organizer: str | None = None
    attendees: list[str] = Field(default_factory=list)

    meeting_type: str | None = None
    location: str | None = None
    status: str | None = None

    notes: str | None = None
    description: str | None = None
    is_recurring: bool | None = None

    validation_warnings: list[str] = Field(default_factory=list)

    raw_data: dict[str, Any]