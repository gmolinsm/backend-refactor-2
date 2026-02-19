"""Assets endpoint (v1)."""
import logging
from fastapi import APIRouter, HTTPException
from typing import List
from services.asset_service import AssetService
from schemas.asset_schema import AssetResponse

logger = logging.getLogger(__name__)
router = APIRouter(tags=["assets"])

asset_service = AssetService()


@router.get("/assets", response_model=List[AssetResponse])
async def get_assets():
    """Return all assets with their signals."""
    try:
        assets = asset_service.get_all_assets()
        if not assets:
            raise HTTPException(status_code=404, detail="No assets found")
        return assets
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Unexpected error in get_assets")
        raise HTTPException(status_code=500, detail=str(e))
