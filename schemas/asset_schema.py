"""Asset API schemas."""
from typing import List
from pydantic import BaseModel, ConfigDict, Field


class SignalSchema(BaseModel):
    """A signal record. Aliases map PascalCase JSON keys to snake_case fields."""

    model_config = ConfigDict(populate_by_name=True)

    signal_gid: str = Field(alias="SignalGId")
    signal_id: str = Field(alias="SignalId")
    signal_name: str = Field(alias="SignalName")
    asset_id: str = Field(alias="AssetId")
    unit: str = Field(alias="Unit")


class AssetResponse(BaseModel):
    """Response payload for a single asset."""

    asset_id: str
    signals: List[SignalSchema]