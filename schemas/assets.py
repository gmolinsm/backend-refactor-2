"""Asset API schemas."""

from pydantic import BaseModel

from schemas.signals import SignalSchema


class AssetResponse(BaseModel):
    """Response payload for a single asset."""

    asset_id: str
    signals: list[SignalSchema]
