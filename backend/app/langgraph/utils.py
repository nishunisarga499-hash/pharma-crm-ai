"""Shared helpers for LangGraph prompts, date handling, and JSON parsing."""
import json
import re
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


try:
    IST = ZoneInfo("Asia/Kolkata")
except ZoneInfoNotFoundError:
    # Windows Python may not have the tzdata package installed; IST is fixed UTC+05:30.
    IST = timezone(timedelta(hours=5, minutes=30))


def get_today_ist() -> tuple[str, str]:
    """Return (ISO date string, weekday name) in Asia/Kolkata."""
    now = datetime.now(IST)
    return now.date().isoformat(), now.strftime("%A")


def validate_iso_date(value: str | None) -> str | None:
    """Return value if it is a valid YYYY-MM-DD ISO date, else None."""
    if not value or not isinstance(value, str):
        return None
    cleaned = value.strip()
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", cleaned):
        return None
    try:
        date.fromisoformat(cleaned)
    except ValueError:
        return None
    return cleaned


def extract_json(text: str) -> dict | None:
    """
    Parse a JSON object from LLM output.
    Returns None if parsing fails or the result is not a JSON object,
    so callers can distinguish invalid JSON from a valid empty object {}.
    """
    if not isinstance(text, str):
        return None
    cleaned = text.strip()
    cleaned = re.sub(r"^```(?:json)?|```$", "", cleaned, flags=re.MULTILINE).strip()
    match = re.search(r"\{.*\}", cleaned, re.DOTALL)
    if match:
        cleaned = match.group(0)
    try:
        parsed = json.loads(cleaned)
    except (json.JSONDecodeError, TypeError):
        return None
    return parsed if isinstance(parsed, dict) else None
