"""General helper utilities."""
from typing import Any


def validate_data(data: Any) -> bool:
    """Return True when data is non-None and non-empty."""
    return bool(data)
