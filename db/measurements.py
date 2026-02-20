"""Database operations for measurements."""
from datetime import datetime
from typing import Dict, List

from sqlalchemy.orm import Session

from db.models import Measurement, Signal


def get_measurements(
    db: Session,
    signal_ids: List[str],
    from_date: datetime,
    to_date: datetime,
) -> List[Dict]:
    """Return measurements for the given signal IDs within [from_date, to_date]."""
    rows = (
        db.query(Measurement, Signal.unit)
        .join(Signal, Measurement.signal_id == Signal.id)
        .filter(
            Measurement.signal_id.in_(signal_ids),
            Measurement.timestamp >= from_date,
            Measurement.timestamp <= to_date,
        )
        .order_by(Measurement.timestamp.desc())
        .all()
    )

    return [
        {
            "signal_id": m.signal_id,
            "timestamp": m.timestamp,
            "value": m.value,
            "unit": unit or "",
        }
        for m, unit in rows
    ]
