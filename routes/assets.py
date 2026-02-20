"""Assets endpoint (v1)."""
import logging
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from auth.dependencies import get_current_user
from db.models import User
from db.session import get_db
from schemas.assets import AssetResponse
from services.asset_service import AssetService

logger = logging.getLogger(__name__)
router = APIRouter(tags=["assets"])
asset_service = AssetService()


@router.get("/assets", response_model=List[AssetResponse])
async def get_assets(
    db: Session = Depends(get_db),
    _current_user: User = Depends(get_current_user),
):
    """Return all assets with their signals."""
    try:
        assets = asset_service.get_all_assets(db)
        if not assets:
            raise HTTPException(status_code=404, detail="No assets found")
        return assets
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Unexpected error in get_assets")
        raise HTTPException(status_code=500, detail=str(e))
