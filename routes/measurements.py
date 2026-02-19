"""Measurements statistics router."""
import logging
from fastapi import APIRouter, HTTPException, Query
from datetime import datetime
from services.measurement_service import MeasurementService
from schemas.measurement_schema import MeasurementStatsResponse

logger = logging.getLogger(__name__)
router = APIRouter(tags=["measurements"])

measurement_service = MeasurementService()


@router.get("/measurements/stats/{signal_id}", response_model=MeasurementStatsResponse)
async def get_signal_stats(
    signal_id: str,
    from_date: str = Query(..., alias="from", description="Start date (ISO format)"),
    to_date: str = Query(..., alias="to", description="End date (ISO format)"),
):
    """Calculate statistics for a signal over a date range.

    Returns count, mean, min, max, median and std_dev for the matching
    measurements.  Returns nulls for the statistical fields when no data
    is found in the requested range.
    """
    try:
        from_dt = datetime.fromisoformat(from_date)
        to_dt = datetime.fromisoformat(to_date)
        return measurement_service.calculate_signal_stats(signal_id, from_dt, to_dt)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception("Unexpected error in get_signal_stats for signal %s", signal_id)
        raise HTTPException(status_code=500, detail=f"Error calculating stats: {str(e)}")
