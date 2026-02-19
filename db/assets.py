"""Database operations for assets."""
from typing import List, Dict
from db.signals import load_signals
from models.assets import AssetResponse
from models.signals import SignalSchema

def get_assets() -> List[AssetResponse]:
    """Return all assets, each grouped with their signals."""
    signals = load_signals()
    assets_dict: Dict[str, Dict] = {}

    for signal in signals:
        asset_id = signal.get("AssetId")
        if asset_id not in assets_dict:
            assets_dict[asset_id] = {"asset_id": asset_id, "signals": []}
        assets_dict[asset_id]["signals"].append(SignalSchema.model_validate(signal))

    return [AssetResponse(**asset) for asset in assets_dict.values()]
