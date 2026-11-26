from datetime import datetime
from typing import Any

from app.models.event import NormalizedEvent
from app.services.ingestion import (
    load_crm_events,
    load_calendar_events,
)
from app.utils.normalization import (
    clean_text,
    parse_date,
    parse_time,
    parse_datetime,
    normalize_email,
)


def normalize_status(value: object) -> str | None:
    """Standardize status capitalization."""

    status = clean_text(value)
    return status.lower() if status else None


def normalize_crm_event(
    record: dict[str, Any],
    index: int = 0,
) -> NormalizedEvent:
    """Convert a CRM record into the common event model."""

    warnings: list[str] = []

    source_id = clean_text(record.get("crm_id"))

    if not source_id:
        source_id = f"crm-missing-id-{index}"
        warnings.append("CRM identifier is missing")

    meeting_date = parse_date(
        record.get("meeting_date"), warnings
    )

    meeting_time = parse_time(
        record.get("meeting_time"), warnings
    )

    start_at = None

    if meeting_date is not None and meeting_time is not None:
        start_at = datetime.combine(
            meeting_date, meeting_time
        )

    title = clean_text(record.get("subject"))

    if not title:
        warnings.append("Meeting title is missing")

    return NormalizedEvent(
        source="crm",
        source_id=source_id,
        title=title,
        meeting_date=meeting_date,
        start_at=start_at,
        client_name=clean_text(record.get("client_name")),
        client_company=clean_text(record.get("client_company")),
        relationship_owner=clean_text(
            record.get("relationship_owner")
        ),
        meeting_type=clean_text(record.get("meeting_type")),
        location=clean_text(record.get("location")),
        status=normalize_status(record.get("status")),
        notes=clean_text(record.get("notes")),
        validation_warnings=warnings,
        raw_data=record,
    )


def normalize_calendar_event(
    record: dict[str, Any],
    index: int = 0,
) -> NormalizedEvent:
    """Convert a Calendar record into the common event model."""

    warnings: list[str] = []

    source_id = clean_text(record.get("event_id"))

    if not source_id:
        source_id = f"calendar-missing-id-{index}"
        warnings.append("Calendar identifier is missing")

    start_at = parse_datetime(
        record.get("start_time"),
        warnings,
        "start_time",
    )

    end_at = parse_datetime(
        record.get("end_time"),
        warnings,
        "end_time",
    )

    title = clean_text(record.get("title"))

    if not title:
        warnings.append("Meeting title is missing")

    organizer = normalize_email(
        record.get("organizer"), warnings
    )

    attendees: list[str] = []
    raw_attendees = record.get("attendees", [])

    if isinstance(raw_attendees, list):
        for attendee in raw_attendees:
            email = normalize_email(attendee, warnings)

            if email and email not in attendees:
                attendees.append(email)
    else:
        warnings.append("Invalid attendees structure")

    recurring = record.get("is_recurring")

    if recurring is not None and not isinstance(recurring, bool):
        warnings.append("Invalid recurrence flag")
        recurring = None

    return NormalizedEvent(
        source="calendar",
        source_id=source_id,
        title=title,
        meeting_date=start_at.date() if start_at else None,
        start_at=start_at,
        end_at=end_at,
        organizer=organizer,
        attendees=attendees,
        location=clean_text(record.get("location")),
        status=normalize_status(record.get("status")),
        description=clean_text(record.get("description")),
        is_recurring=recurring,
        validation_warnings=warnings,
        raw_data=record,
    )


def normalize_all_events() -> list[NormalizedEvent]:
    """Load and normalize events from both data sources."""

    crm_events = [
        normalize_crm_event(record, index)
        for index, record in enumerate(load_crm_events())
    ]

    calendar_events = [
        normalize_calendar_event(record, index)
        for index, record in enumerate(load_calendar_events())
    ]

    return crm_events + calendar_events