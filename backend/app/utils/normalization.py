import re
from datetime import date, datetime, time


def clean_text(value: object) -> str | None:
    """Remove unnecessary whitespace from text."""

    if not isinstance(value, str):
        return None

    cleaned = " ".join(value.split())
    return cleaned or None


def parse_date(
    value: object,
    warnings: list[str],
) -> date | None:
    """Parse supported date formats."""

    text = clean_text(value)

    if not text:
        warnings.append("Meeting date is missing")
        return None

    try:
        return date.fromisoformat(text)
    except ValueError:
        pass

    # Handle the malformed date format in the CRM dataset.
    try:
        result = datetime.strptime(text, "%m-%d/%Y").date()

        warnings.append(
            f"Non-standard date normalized: {text}"
        )

        return result

    except ValueError:
        warnings.append(f"Invalid meeting date: {text}")
        return None


def parse_time(
    value: object,
    warnings: list[str],
) -> time | None:
    """Parse meeting time without inventing missing values."""

    text = clean_text(value)

    if not text:
        warnings.append("Meeting time is missing")
        return None

    try:
        return time.fromisoformat(text)

    except ValueError:
        warnings.append(f"Invalid meeting time: {text}")
        return None


def parse_datetime(
    value: object,
    warnings: list[str],
    field_name: str,
) -> datetime | None:
    """Parse ISO timestamps while preserving timezone offsets."""

    text = clean_text(value)

    if not text:
        warnings.append(f"{field_name} is missing")
        return None

    try:
        if "T" not in text and " " not in text:
            raise ValueError("Time component is missing")

        return datetime.fromisoformat(text)

    except ValueError:
        warnings.append(
            f"Invalid {field_name}: {text}"
        )

        return None


def normalize_email(
    value: object,
    warnings: list[str],
) -> str | None:
    """Normalize email addresses and flag invalid values."""

    text = clean_text(value)

    if not text:
        return None

    normalized = text.lower()

    if "[at]" in normalized:
        normalized = normalized.replace("[at]", "@")

        warnings.append(
            f"Malformed email normalized: {text}"
        )

    if not re.fullmatch(
        r"[^@\s]+@[^@\s]+\.[^@\s]+",
        normalized,
    ):
        warnings.append(f"Invalid email address: {text}")
        return None

    return normalized