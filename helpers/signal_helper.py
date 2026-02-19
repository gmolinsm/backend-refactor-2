"""Signal lookup helpers."""
from typing import List, Dict, Optional


def get_signal_by_id(signal_id: str, signals: List[Dict]) -> Optional[Dict]:
    """Return the first signal matching signal_id, or None."""
    return next((s for s in signals if s.get("SignalId") == signal_id), None)


def filter_signals_by_asset(asset_id: str, signals: List[Dict]) -> List[Dict]:
    """Return all signals belonging to the given asset."""
    return [s for s in signals if s.get("AssetId") == asset_id]
