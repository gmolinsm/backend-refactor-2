"""Measurement domain model."""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class MeasurementModel(BaseModel):
    """Single measurement reading."""
    signal_id: str
    timestamp: datetime
    value: float
    unit: Optional[str] = None


def create_measurement(signal_id: str, timestamp: datetime, value: float) -> MeasurementModel:
    """Factory function to create a MeasurementModel."""
    return MeasurementModel(signal_id=signal_id, timestamp=timestamp, value=value)
