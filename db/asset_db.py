"""Database operations for assets."""
import logging
from typing import List, Dict
from db.signal_db import load_signals

logger = logging.getLogger(__name__)


def get_assets() -> List[Dict]:
    """Return all assets, each grouped with their signals."""
    signals = load_signals()
    assets_dict: Dict[str, Dict] = {}

    for signal in signals:
        asset_id = signal.get("AssetId")
        if asset_id not in assets_dict:
            assets_dict[asset_id] = {"asset_id": asset_id, "signals": []}
        assets_dict[asset_id]["signals"].append(signal)

    return list(assets_dict.values())
