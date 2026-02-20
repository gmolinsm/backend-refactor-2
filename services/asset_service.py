"""Asset service layer."""
import logging
import statistics
from typing import List

from sqlalchemy.orm import Session

from db.assets import get_assets
from schemas.assets import AssetResponse

logger = logging.getLogger(__name__)


class AssetService:
    """Service for managing assets."""

    def get_all_assets(self, db: Session) -> List[AssetResponse]:
        """Return all assets with their associated signals."""
        assets = get_assets(db)
        logger.debug("Returning %d assets", len(assets))
        return assets
