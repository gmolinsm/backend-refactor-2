"""Asset API schemas."""
from typing import List
from pydantic import BaseModel, field_validator


class SignalSchema(BaseModel):
    """A signal record as stored in signal.json (PascalCase keys preserved)."""

    SignalGId: str
    SignalId: str
    SignalName: str
    AssetId: str
    Unit: str

    @field_validator("SignalGId", "SignalId", "SignalName", "AssetId")
    @classmethod
    def must_be_non_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("field must not be empty")
        return v


class AssetResponse(BaseModel):
    """Response payload for a single asset."""

    asset_id: str
    signals: List[SignalSchema]

    @field_validator("asset_id")
    @classmethod
    def asset_id_must_be_non_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("asset_id must not be empty")
        return v
