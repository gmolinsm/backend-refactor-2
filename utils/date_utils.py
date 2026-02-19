"""Date and time utilities."""
from datetime import datetime


def parse_date(date_str: str) -> datetime:
    """Parse ISO-format date string to datetime."""
    return datetime.fromisoformat(date_str)


def validate_date_range(from_date: datetime, to_date: datetime) -> bool:
    """Return True if from_date is strictly before to_date."""
    return from_date < to_date
