"""Assets endpoint (v1)."""
import logging
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from auth.dependencies import get_current_user
from db.models import User
from db.session import get_db
from schemas.assets import AssetResponse
from services.asset_service import AssetService

logger = logging.getLogger(__name__)
router = APIRouter()
asset_service = AssetService()


@router.get("/assets", response_model=List[AssetResponse])
async def get_assets(
    offset: Optional[int] = Query(None, ge=0, description="Number of records to skip"),
    limit: Optional[int] = Query(None, ge=1, description="Maximum number of records to return"),
    db: Session = Depends(get_db),
    _current_user: User = Depends(get_current_user),
):
    """Return assets with their signals."""
    try:
        assets = asset_service.get_all_assets(db, offset=offset, limit=limit)
        if not assets:
            raise HTTPException(status_code=404, detail="No assets found")
        return assets
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Unexpected error in get_assets")
        raise HTTPException(status_code=500, detail=str(e))
