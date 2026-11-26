from typing import Literal

from pydantic import BaseModel, Field

from app.models.event import NormalizedEvent


class SourceValue(BaseModel):
    """A field value and its original data source."""

    source: Literal["crm", "calendar"]
    source_id: str
    value: str | bool | list[str]


class FieldResolution(BaseModel):
    """Selected field value with provenance and alternatives."""

    value: str | bool | list[str]
    source: Literal["crm", "calendar"]
    source_id: str

    alternatives: list[SourceValue] = Field(
        default_factory=list
    )

    conflict: bool = False
    note: str | None = None


class MatchEvidence(BaseModel):
    """Explain why two records were matched."""

    crm_id: str
    calendar_id: str
    score: int
    reasons: list[str]


class ReconciledMeeting(BaseModel):
    """Unified meeting with conflicts and source information."""

    meeting_id: str

    fields: dict[str, FieldResolution]

    sources: list[str]

    source_records: list[NormalizedEvent]

    conflict_fields: list[str] = Field(
        default_factory=list
    )

    duplicate_candidates: list[str] = Field(
        default_factory=list
    )

    match_details: list[MatchEvidence] = Field(
        default_factory=list
    )

    validation_warnings: list[str] = Field(
        default_factory=list
    )