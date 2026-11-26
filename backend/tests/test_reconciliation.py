from collections import Counter
from datetime import date

from app.services.normalizer import normalize_all_events
from app.services.reconciler import reconcile_events
from app.utils.normalization import (
    parse_date,
    normalize_email,
)


def test_normalization_preserves_all_records():
    events = normalize_all_events()

    assert len(events) == 42
    assert sum(e.source == "crm" for e in events) == 20
    assert sum(e.source == "calendar" for e in events) == 22


def test_malformed_date_normalization():
    warnings = []

    result = parse_date("03-15/2025", warnings)

    assert result == date(2025, 3, 15)
    assert warnings


def test_malformed_email_normalization():
    warnings = []

    result = normalize_email(
        "raj.patel[at]atlasvc.com", warnings
    )

    assert result == "raj.patel@atlasvc.com"
    assert warnings


def test_reconciliation_preserves_source_records():
    events = normalize_all_events()
    meetings = reconcile_events(events)

    expected = Counter(
        (event.source, event.source_id)
        for event in events
    )

    actual = Counter(
        (record.source, record.source_id)
        for meeting in meetings
        for record in meeting.source_records
    )

    assert actual == expected
    assert len(meetings) == 24


def test_duplicate_detection():
    meetings = reconcile_events(normalize_all_events())

    meeting = next(
        m for m in meetings
        if m.meeting_id == "meeting-CRM-1005"
    )

    assert "CAL-A6" in meeting.duplicate_candidates
    assert len(meeting.source_records) == 3


def test_location_conflict():
    meetings = reconcile_events(normalize_all_events())

    meeting = next(
        m for m in meetings
        if m.meeting_id == "meeting-CRM-1002"
    )

    location = meeting.fields["location"]

    assert location.conflict is True
    assert location.source == "calendar"
    assert location.source_id == "CAL-A2"

    assert any(
        value.source == "crm"
        for value in location.alternatives
    )


def test_status_conflict():
    meetings = reconcile_events(normalize_all_events())

    meeting = next(
        m for m in meetings
        if m.meeting_id == "meeting-CRM-1009"
    )

    status = meeting.fields["status"]

    assert status.value == "cancelled"
    assert status.source == "crm"
    assert status.conflict is True

    assert any(
        value.value == "confirmed"
        for value in status.alternatives
    )


def test_recurring_meetings_remain_separate():
    meetings = reconcile_events(normalize_all_events())

    first = next(
        m for m in meetings
        if any(
            r.source_id == "CAL-A3"
            for r in m.source_records
        )
    )

    second = next(
        m for m in meetings
        if any(
            r.source_id == "CAL-A18"
            for r in m.source_records
        )
    )

    assert first.meeting_id != second.meeting_id


def test_missing_time_uses_calendar_value():
    meetings = reconcile_events(normalize_all_events())

    meeting = next(
        m for m in meetings
        if m.meeting_id == "meeting-CRM-1007"
    )

    assert meeting.fields["start_at"].source == "calendar"
    assert meeting.validation_warnings


def test_timezone_ambiguity_is_preserved():
    meetings = reconcile_events(normalize_all_events())

    meeting = next(
        m for m in meetings
        if m.meeting_id == "meeting-CRM-1004"
    )

    start = meeting.fields["start_at"]

    assert start.conflict is True
    assert start.note is not None
    assert "Timezone" in start.note