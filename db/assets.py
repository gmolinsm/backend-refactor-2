"""Database operations for assets."""

from sqlalchemy.orm import Session, joinedload

from db.models import Asset
from schemas.assets import AssetResponse
from schemas.signals import SignalSchema


def get_assets(
    db: Session, offset: int | None = None, limit: int | None = None
) -> list[AssetResponse]:
    """Return assets, each with their associated signals. Supports optional offset/limit pagination."""
    q = db.query(Asset).options(joinedload(Asset.signals))
    if offset is not None:
        q = q.offset(offset)
    if limit is not None:
        q = q.limit(limit)
    assets = q.all()
    return [
        AssetResponse(
            asset_id=asset.id,
            signals=[
                SignalSchema.model_validate(
                    {
                        "SignalGId": sig.gid,
                        "SignalId": sig.id,
                        "SignalName": sig.name,
                        "AssetId": sig.asset_id,
                        "Unit": sig.unit or "",
                    }
                )
                for sig in asset.signals
            ],
        )
        for asset in assets
    ]
