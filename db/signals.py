"""Database operations for signals."""
from typing import Dict, List

from sqlalchemy.orm import Session

from db.models import Signal


def load_signals(db: Session) -> List[Dict]:
    """Return all signals as plain dicts."""
    return [
        {
            "SignalId": s.id,
            "SignalGId": s.gid,
            "SignalName": s.name,
            "AssetId": s.asset_id,
            "Unit": s.unit or "",
        }
        for s in db.query(Signal).all()
    ]
