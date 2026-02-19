"""Signal domain model."""
from pydantic import BaseModel


class SignalModel(BaseModel):
    """Matches the shape of records in signal.json."""
    signal_gid: str
    signal_id: str
    signal_name: str
    asset_id: str
    unit: str
