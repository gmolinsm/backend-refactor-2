"""Legacy measurements router."""
import logging
from fastapi import APIRouter, HTTPException, Query
from typing import List, Optional
from utils.date_utils import parse_date, validate_date_range
from utils.measurement_utils import format_measurement
from db.measurement_db import get_measurements
from helpers.routers_cleanup import cleanup
from schemas.measurement_schema import MeasurementResponse

logger = logging.getLogger(__name__)

router = APIRouter(tags=["measurements legacy"])


@router.get("/measurements", response_model=List[MeasurementResponse])
async def get_measurements_endpoint(
    signal_ids: str = Query(..., description="Comma-separated signal IDs"),
    from_date: str = Query(..., alias="from", description="Start date (ISO format)"),
    to_date: str = Query(..., alias="to", description="End date (ISO format)"),
    limit: Optional[int] = Query(None, ge=1, description="Maximum number of records to return"),
):
    """Get measurements for specified signals and date range.

    Use `limit` to cap the number of returned rows (e.g. `?limit=500`).
    Without `limit` all matching records are returned.
    """
    try:
        signal_id_list = [sid.strip() for sid in signal_ids.split(",")]
        from_dt = parse_date(from_date)
        to_dt = parse_date(to_date)

        if not validate_date_range(from_dt, to_dt):
            raise HTTPException(status_code=400, detail="Invalid date range: 'from' must be before 'to'")

        measurements = get_measurements(signal_id_list, from_dt, to_dt)
        if limit is not None:
            measurements = measurements[:limit]

        logger.debug("Returning %d measurements for signals %s", len(measurements), signal_id_list)
        return [format_measurement(m) for m in measurements]

    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Invalid input: {str(e)}")
    except Exception as e:
        logger.exception("Unexpected error in get_measurements")
        raise HTTPException(status_code=500, detail=str(e))


cleanup(router)
