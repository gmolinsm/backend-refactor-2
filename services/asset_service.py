"""Asset service layer."""
import logging
from typing import List
from db.assets import get_assets
from models.assets import AssetResponse

logger = logging.getLogger(__name__)


class AssetService:
    """Service for managing assets."""

    def get_all_assets(self) -> List[AssetResponse]:
        """Return all assets with their associated signals."""
        assets = get_assets()
        logger.debug("Returning %d assets", len(assets))
        return assets
