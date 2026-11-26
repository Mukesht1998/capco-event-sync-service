from collections import defaultdict
from datetime import datetime

from app.models.event import NormalizedEvent
from app.models.meeting import (
    SourceValue,
    FieldResolution,
    MatchEvidence,
    ReconciledMeeting,
)
from app.services.matcher import (
    MatchCandidate,
    find_matches,
    title_score,
    time_difference,
)
from app.services.normalizer import normalize_all_events


# Define field-level source precedence.
FIELD_PREFERENCES = {
    "title": "crm",
    "meeting_date": "calendar",
    "start_at": "calendar",
    "end_at": "calendar",
    "client_name": "crm",
    "client_company": "crm",
    "relationship_owner": "crm",
    "meeting_type": "crm",
    "organizer": "calendar",
    "attendees": "calendar",
    "location": "calendar",
    "status": "crm",
    "notes": "crm",
    "description": "calendar",
    "is_recurring": "calendar",
}


def has_value(
    event: NormalizedEvent,
    field_name: str,
) -> bool:
    """Check whether a field has an available value."""

    value = getattr(event, field_name)

    if field_name == "attendees":
        return (
            event.source == "calendar"
            and isinstance(
                event.raw_data.get("attendees"), list
            )
        )

    return value is not None and value != ""


def values_equal(first: object, second: object) -> bool:
    """Compare normalized values for conflict detection."""

    if isinstance(first, str) and isinstance(second, str):
        return first.casefold() == second.casefold()

    if isinstance(first, list) and isinstance(second, list):
        return set(first) == set(second)

    return first == second


def is_likely_duplicate(
    primary: NormalizedEvent,
    candidate: NormalizedEvent,
) -> bool:
    """Identify likely duplicates within calendar records."""

    if primary.meeting_date != candidate.meeting_date:
        return False

    if primary.is_recurring or candidate.is_recurring:
        return False

    if (
        not primary.organizer
        or primary.organizer != candidate.organizer
    ):
        return False

    common_attendees = (
        set(primary.attendees)
        & set(candidate.attendees)
    ) - {primary.organizer}

    if not common_attendees:
        return False

    minutes, mixed_timezone = time_difference(
        primary, candidate
    )

    if (
        minutes is None
        or mixed_timezone
        or minutes > 30
    ):
        return False

    if title_score(primary.title, candidate.title) == 0:
        return False

    # Require overlapping meeting intervals.
    if not all([
        primary.start_at,
        primary.end_at,
        candidate.start_at,
        candidate.end_at,
    ]):
        return False

    try:
        return (
            primary.start_at < candidate.end_at
            and candidate.start_at < primary.end_at
        )
    except TypeError:
        return False


def resolve_field(
    field_name: str,
    preferred_source: str,
    records: list[NormalizedEvent],
) -> FieldResolution | None:
    """Select a field value and preserve all alternatives."""

    available = [
        record for record in records
        if has_value(record, field_name)
    ]

    if not available:
        return None

    # Stable sorting preserves primary calendar priority.
    available.sort(
        key=lambda record: record.source != preferred_source
    )

    selected = available[0]

    selected_value = getattr(selected, field_name)

    alternatives: list[SourceValue] = []
    conflict = False
    note = None

    for record in available[1:]:

        other_value = getattr(record, field_name)

        alternatives.append(
            SourceValue(
                source=record.source,
                source_id=record.source_id,
                value=record.model_dump(
                    mode="json"
                )[field_name],
            )
        )

        if not values_equal(selected_value, other_value):
            conflict = True

        if (
            isinstance(selected_value, datetime)
            and isinstance(other_value, datetime)
            and (
                (selected_value.utcoffset() is None)
                != (other_value.utcoffset() is None)
            )
        ):
            conflict = True
            note = (
                "Timezone information differs. "
                "Timestamp equivalence cannot be verified."
            )

    return FieldResolution(
        value=selected.model_dump(
            mode="json"
        )[field_name],
        source=selected.source,
        source_id=selected.source_id,
        alternatives=alternatives,
        conflict=conflict,
        note=note,
    )


def build_meeting(
    records: list[NormalizedEvent],
    matches: list[MatchCandidate] | None = None,
    duplicates: list[str] | None = None,
) -> ReconciledMeeting:
    """Build one unified meeting from its source records."""

    fields: dict[str, FieldResolution] = {}

    for field_name, preferred_source in (
        FIELD_PREFERENCES.items()
    ):
        resolution = resolve_field(
            field_name,
            preferred_source,
            records,
        )

        if resolution is not None:
            fields[field_name] = resolution

    warnings = [
        f"{record.source_id}: {warning}"
        for record in records
        for warning in record.validation_warnings
    ]

    match_details = [
        MatchEvidence(
            crm_id=match.crm.source_id,
            calendar_id=match.calendar.source_id,
            score=match.score,
            reasons=match.reasons,
        )
        for match in (matches or [])
    ]

    return ReconciledMeeting(
        meeting_id=f"meeting-{records[0].source_id}",
        fields=fields,
        sources=sorted({
            record.source for record in records
        }),
        source_records=records,
        conflict_fields=[
            name for name, resolution in fields.items()
            if resolution.conflict
        ],
        duplicate_candidates=duplicates or [],
        match_details=match_details,
        validation_warnings=warnings,
    )


def reconcile_events(
    events: list[NormalizedEvent],
) -> list[ReconciledMeeting]:
    """Reconcile matched, duplicate and unmatched events."""

    matches = find_matches(events)

    grouped_matches: dict[
        str, list[MatchCandidate]
    ] = defaultdict(list)

    for match in matches:
        grouped_matches[match.crm.source_id].append(
            match
        )

    meetings: list[ReconciledMeeting] = []
    used_calendar_ids: set[str] = set()

    crm_events = [
        event for event in events
        if event.source == "crm"
    ]

    calendar_events = [
        event for event in events
        if event.source == "calendar"
    ]

    for crm in crm_events:

        candidates = sorted(
            grouped_matches.get(crm.source_id, []),
            key=lambda match: (
                -match.score,
                match.calendar.source_id,
            ),
        )

        records = [crm]
        accepted_matches: list[MatchCandidate] = []
        duplicates: list[str] = []

        if candidates:
            primary = candidates[0]

            records.append(primary.calendar)
            accepted_matches.append(primary)

            used_calendar_ids.add(
                primary.calendar.source_id
            )

            for candidate in candidates[1:]:

                if is_likely_duplicate(
                    primary.calendar,
                    candidate.calendar,
                ):
                    records.append(candidate.calendar)
                    accepted_matches.append(candidate)

                    duplicates.append(
                        candidate.calendar.source_id
                    )

                    used_calendar_ids.add(
                        candidate.calendar.source_id
                    )

        meetings.append(
            build_meeting(
                records,
                accepted_matches,
                duplicates,
            )
        )

    # Preserve every calendar record that was not merged.
    for calendar in calendar_events:

        if calendar.source_id not in used_calendar_ids:
            meetings.append(
                build_meeting([calendar])
            )

    return meetings


def get_reconciled_meetings() -> list[ReconciledMeeting]:
    """Load, normalize, match and reconcile both sources."""

    return reconcile_events(normalize_all_events())