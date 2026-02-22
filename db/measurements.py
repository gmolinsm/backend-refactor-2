"""Database operations for measurements."""
from datetime import datetime
from typing import List, Optional

from sqlalchemy.orm import Session

from db.models import Measurement, Signal
from schemas.measurements import MeasurementResponse


def get_measurements(
    db: Session,
    signal_ids: List[str],
    from_date: datetime,
    to_date: datetime,
    offset: Optional[int] = None,
    limit: Optional[int] = None,
) -> List[MeasurementResponse]:
    """Return measurements for the given signal IDs within [from_date, to_date]. Supports optional offset/limit pagination."""
    q = (
        db.query(Measurement, Signal.unit)
        .join(Signal, Measurement.signal_id == Signal.id)
        .filter(
            Measurement.signal_id.in_(signal_ids),
            Measurement.timestamp >= from_date,
            Measurement.timestamp <= to_date,
        )
        .order_by(Measurement.timestamp.desc())
    )
    if offset is not None:
        q = q.offset(offset)
    if limit is not None:
        q = q.limit(limit)
    rows = q.all()

    return [
        MeasurementResponse(
            signal_id=m.signal_id,
            timestamp=m.timestamp,
            value=m.value,
            unit=unit or "",
        )
        for m, unit in rows
    ]
