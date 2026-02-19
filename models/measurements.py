"""Measurement API schemas."""
from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, field_validator, model_validator


class MeasurementRequest(BaseModel):
    """Request schema for measurements endpoint."""

    signal_ids: List[str]
    from_date: datetime
    to_date: datetime

class MeasurementResponse(BaseModel):
    """Response schema for a single measurement reading."""

    signal_id: str
    timestamp: datetime
    value: float
    unit: Optional[str] = None

class MeasurementStatsResponse(BaseModel):
    """Response schema for the signal statistics endpoint."""

    signal_id: str
    from_date: str
    to_date: str
    count: int
    mean: Optional[float] = None
    min: Optional[float] = None
    max: Optional[float] = None
    median: Optional[float] = None
    std_dev: Optional[float] = None

