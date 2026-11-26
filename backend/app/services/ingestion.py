import json
from pathlib import Path
from typing import Any


DATA_DIR = Path(__file__).resolve().parents[3] / "data"


def load_json_file(file_path: Path) -> list[dict[str, Any]]:
    """Load JSON records and validate the dataset structure."""

    try:
        with file_path.open("r", encoding="utf-8") as file:
            records = json.load(file)

    except FileNotFoundError as exc:
        raise FileNotFoundError(
            f"Data file not found: {file_path.name}"
        ) from exc

    except json.JSONDecodeError as exc:
        raise ValueError(
            f"Invalid JSON in file: {file_path.name}"
        ) from exc

    if not isinstance(records, list):
        raise ValueError(
            f"Expected a list of records in {file_path.name}"
        )

    if not all(isinstance(record, dict) for record in records):
        raise ValueError(
            f"Invalid record structure in {file_path.name}"
        )

    return records


def load_crm_events() -> list[dict[str, Any]]:
    """Load CRM meeting records."""
    return load_json_file(DATA_DIR / "crm_events.json")


def load_calendar_events() -> list[dict[str, Any]]:
    """Load calendar meeting records."""
    return load_json_file(DATA_DIR / "calendar_events.json")