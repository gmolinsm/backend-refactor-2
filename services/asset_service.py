"""Asset service layer."""
import logging
from typing import List, Dict
from db.asset_db import get_assets
from utils.asset_helper import format_asset_response

logger = logging.getLogger(__name__)


class AssetService:
    """Service for managing assets."""

    def get_all_assets(self) -> List[Dict]:
        """Return all assets with their associated signals."""
        assets = get_assets()
        logger.debug("Returning %d assets", len(assets))
        return [format_asset_response(asset) for asset in assets]
