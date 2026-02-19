"""Asset formatting utilities."""
from typing import Dict


def format_asset_response(asset_data: Dict) -> Dict:
    """Format asset dict for API response."""
    return {
        "asset_id": asset_data.get("asset_id"),
        "signals": asset_data.get("signals", []),
    }
