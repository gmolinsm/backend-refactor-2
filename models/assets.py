"""Asset API schemas."""
from typing import List
from pydantic import BaseModel
from models.signals import SignalSchema

class AssetResponse(BaseModel):
    """Response payload for a single asset."""

    asset_id: str
    signals: List[SignalSchema]