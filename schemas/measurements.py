"""Measurement API schemas."""

from datetime import datetime

from pydantic import BaseModel


class MeasurementRequest(BaseModel):
    """Request schema for measurements endpoint."""

    signal_ids: list[str]
    from_date: datetime
    to_date: datetime


class MeasurementResponse(BaseModel):
    """Response schema for a single measurement reading."""

    signal_id: str
    timestamp: datetime
    value: float
    unit: str | None = None


class MeasurementStatsResponse(BaseModel):
    """Response schema for the signal statistics endpoint."""

    signal_id: str
    from_date: str
    to_date: str
    count: int
    mean: float | None = None
    min: float | None = None
    max: float | None = None
    median: float | None = None
    std_dev: float | None = None
