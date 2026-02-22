"""Legacy measurements router."""

import logging
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from auth.dependencies import get_current_user
from db.measurements import get_measurements
from db.models import User
from db.session import get_db
from schemas.measurements import MeasurementResponse

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/measurements", response_model=list[MeasurementResponse])
async def get_measurements_endpoint(
    signal_ids: str = Query(..., description="Comma-separated signal IDs"),
    from_date: str = Query(..., alias="from", description="Start date (ISO format)"),
    to_date: str = Query(..., alias="to", description="End date (ISO format)"),
    offset: int | None = Query(None, ge=0, description="Number of records to skip"),
    limit: int | None = Query(None, ge=1, description="Maximum number of records to return"),
    db: Session = Depends(get_db),
    _current_user: User = Depends(get_current_user),
):
    """Get measurements for specified signals and date range.

    Use `offset` and `limit` to paginate results (e.g. `?offset=100&limit=100`).
    Without pagination parameters all matching records are returned.
    """
    try:
        signal_id_list = [sid.strip() for sid in signal_ids.split(",")]
        from_dt = datetime.fromisoformat(from_date)
        to_dt = datetime.fromisoformat(to_date)

        if from_dt >= to_dt:
            raise HTTPException(
                status_code=400, detail="Invalid date range: 'from' must be before 'to'"
            )

        measurements = get_measurements(
            db, signal_id_list, from_dt, to_dt, offset=offset, limit=limit
        )

        logger.debug("Returning %d measurements for signals %s", len(measurements), signal_id_list)
        return measurements

    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Invalid input: {str(e)}") from e
    except Exception as e:
        logger.exception("Unexpected error in get_measurements")
        raise HTTPException(status_code=500, detail=str(e)) from e
