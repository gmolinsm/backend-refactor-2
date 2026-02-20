"""Database operations for assets."""
from typing import List

from sqlalchemy.orm import Session, joinedload

from db.models import Asset
from schemas.assets import AssetResponse
from schemas.signals import SignalSchema


def get_assets(db: Session) -> List[AssetResponse]:
    """Return all assets, each with their associated signals."""
    assets = db.query(Asset).options(joinedload(Asset.signals)).all()
    return [
        AssetResponse(
            asset_id=asset.id,
            signals=[
                SignalSchema.model_validate({
                    "SignalGId": sig.gid,
                    "SignalId": sig.id,
                    "SignalName": sig.name,
                    "AssetId": sig.asset_id,
                    "Unit": sig.unit or "",
                })
                for sig in asset.signals
            ],
        )
        for asset in assets
    ]
