import re
from dataclasses import dataclass

from app.models.event import NormalizedEvent


TITLE_ALIASES = {
    "dd": "due diligence",
    "lpac": "lp advisory committee",
    "qbr": "quarterly business review",
}

STOP_WORDS = {
    "a", "an", "the", "and", "for", "with",
    "meeting", "session", "discussion", "call",
}


@dataclass
class MatchCandidate:
    crm: NormalizedEvent
    calendar: NormalizedEvent
    score: int
    reasons: list[str]


def normalize_identity(value: str | None) -> str:
    """Normalize names and email usernames for comparison."""

    return re.sub(
        r"[^a-z0-9]", "", (value or "").casefold()
    )


def title_tokens(value: str | None) -> set[str]:
    """Extract meaningful words from a meeting title."""

    text = (value or "").casefold()

    for abbreviation, expanded in TITLE_ALIASES.items():
        text = re.sub(
            rf"\b{abbreviation}\b", expanded, text
        )

    tokens = set(re.findall(r"[a-z0-9]+", text))

    return tokens - STOP_WORDS


def title_score(
    first: str | None,
    second: str | None,
) -> int:
    """Score title similarity using shared meaningful words."""

    left = title_tokens(first)
    right = title_tokens(second)

    if not left or not right:
        return 0

    overlap = len(left & right) / min(
        len(left), len(right)
    )

    if overlap >= 0.66:
        return 3

    if overlap >= 0.4:
        return 2

    return 1 if overlap > 0 else 0


def time_difference(
    crm: NormalizedEvent,
    calendar: NormalizedEvent,
) -> tuple[float | None, bool]:
    """Return the time difference and timezone ambiguity."""

    first = crm.start_at
    second = calendar.start_at

    if first is None or second is None:
        return None, False

    mixed_timezone = (
        (first.utcoffset() is None)
        != (second.utcoffset() is None)
    )

    if mixed_timezone:
        # Compare displayed clock times only.
        # This is not a verified timezone conversion.
        first = first.replace(tzinfo=None)
        second = second.replace(tzinfo=None)

    minutes = abs(
        (first - second).total_seconds()
    ) / 60

    return minutes, mixed_timezone


def evaluate_match(
    crm: NormalizedEvent,
    calendar: NormalizedEvent,
) -> MatchCandidate | None:
    """Evaluate whether two records represent one meeting."""

    if (
        crm.meeting_date is None
        or crm.meeting_date != calendar.meeting_date
    ):
        return None

    reasons = ["Same meeting date"]

    participants = {
        normalize_identity(email.split("@")[0])
        for email in calendar.attendees
        + [calendar.organizer or ""]
    }

    client = normalize_identity(crm.client_name)
    owner = normalize_identity(crm.relationship_owner)

    has_named_client = bool(
        client and client != "multiple"
    )

    client_match = (
        has_named_client and client in participants
    )

    owner_match = bool(
        owner and owner in participants
    )

    topic_score = title_score(
        crm.title, calendar.title
    )

    minutes, mixed_timezone = time_difference(
        crm, calendar
    )

    # External client meetings.
    if has_named_client:

        if not client_match:
            return None

        if not owner_match and topic_score < 2:
            return None

        if minutes is None:
            if not owner_match or topic_score < 2:
                return None

        elif mixed_timezone:
            if (
                minutes > 360
                or not owner_match
                or topic_score < 2
            ):
                return None

        elif minutes > 180:
            return None

        elif minutes > 30 and topic_score < 2:
            return None

    # Internal or multiple-client meetings.
    else:

        if (
            not owner_match
            or topic_score < 2
            or minutes is None
            or mixed_timezone
            or minutes > 30
        ):
            return None

    score = 0

    if client_match:
        score += 4
        reasons.append("Client matches calendar participant")

    if owner_match:
        score += 2
        reasons.append("Relationship owner matches participant")

    score += topic_score

    if topic_score:
        reasons.append(
            f"Title similarity score: {topic_score}/3"
        )

    if minutes is None:
        reasons.append("Meeting time missing in one source")

    elif mixed_timezone:
        reasons.append(
            "Timezone ambiguity: "
            f"{minutes:g}-minute clock-time difference"
        )

    else:
        if minutes <= 5:
            score += 3
        elif minutes <= 30:
            score += 2
        else:
            score += 1

        reasons.append(
            f"Meeting time difference: {minutes:g} minutes"
        )

    return MatchCandidate(
        crm=crm,
        calendar=calendar,
        score=score,
        reasons=reasons,
    )


def find_matches(
    events: list[NormalizedEvent],
) -> list[MatchCandidate]:
    """Find the strongest CRM candidate for each calendar event."""

    crm_events = [
        event for event in events
        if event.source == "crm"
    ]

    calendar_events = [
        event for event in events
        if event.source == "calendar"
    ]

    matches: list[MatchCandidate] = []

    for calendar in calendar_events:

        candidates: list[MatchCandidate] = []

        for crm in crm_events:

            candidate = evaluate_match(crm, calendar)

            if candidate is not None:
                candidates.append(candidate)

        candidates.sort(
            key=lambda candidate: candidate.score,
            reverse=True,
        )

        if not candidates:
            continue

        # Avoid automatically selecting ambiguous matches.
        if (
            len(candidates) > 1
            and candidates[0].score
            - candidates[1].score <= 1
        ):
            continue

        matches.append(candidates[0])

    return matches