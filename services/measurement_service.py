"""Measurement service — business logic for time-series statistics."""
import logging
import statistics
from datetime import datetime

from sqlalchemy.orm import Session

from db.measurements import get_measurements
from schemas.measurements import MeasurementStatsResponse

logger = logging.getLogger(__name__)


class MeasurementService:
    """Service for managing measurements."""

    def calculate_signal_stats(
        self,
        db: Session,
        signal_id: str,
        from_date: datetime,
        to_date: datetime,
    ) -> MeasurementStatsResponse:
        """Calculate statistics for a signal over a date range."""
        if from_date >= to_date:
            raise ValueError("Invalid date range: 'from' must be before 'to'")

        measurements = get_measurements(db, [signal_id], from_date, to_date)
        logger.debug("Found %d measurements for signal %s", len(measurements), signal_id)

        if not measurements:
            return MeasurementStatsResponse(
                signal_id=signal_id,
                from_date=from_date.isoformat(),
                to_date=to_date.isoformat(),
                count=0,
            )

        values = [m["value"] for m in measurements]

        return MeasurementStatsResponse(
            signal_id=signal_id,
            from_date=from_date.isoformat(),
            to_date=to_date.isoformat(),
            count=len(values),
            mean=round(statistics.mean(values), 2),
            min=round(min(values), 2),
            max=round(max(values), 2),
            median=round(statistics.median(values), 2),
            std_dev=round(statistics.stdev(values), 2) if len(values) > 1 else 0.0,
        )
