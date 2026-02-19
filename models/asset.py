"""Asset domain model."""
from typing import List
from pydantic import BaseModel


class AssetModel(BaseModel):
    """Asset with its associated signals."""
    asset_id: str
    signals: List[dict]


def create_asset(asset_id: str, signals: list) -> AssetModel:
    """Factory function to create an AssetModel."""
    return AssetModel(asset_id=asset_id, signals=signals)
