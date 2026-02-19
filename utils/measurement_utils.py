"""Measurement utilities."""
from typing import Dict


def format_measurement(measurement: Dict) -> Dict:
    """Normalise a raw measurement dict for API responses."""
    return {
        "signal_id": measurement.get("signal_id"),
        "timestamp": measurement.get("timestamp"),
        "value": measurement.get("value"),
        "unit": measurement.get("unit"),
    }
