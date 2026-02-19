"""Database operations for measurements."""
import csv
import logging
import os
from datetime import datetime
from functools import lru_cache
from typing import List, Dict

from utils.date_utils import validate_date_range

logger = logging.getLogger(__name__)


@lru_cache(maxsize=1)
def _load_all_measurements() -> List[Dict]:
    """Load and cache all measurements from CSV at startup.

    Values in the CSV use European decimal format (comma as separator),
    e.g. '116,129' means 116.129.  The CSV has no Unit column; unit is
    resolved from signal metadata when returned by get_measurements().
    """
    csv_path = os.path.join(os.path.dirname(__file__), "..", "data", "measurements.csv")
    measurements: List[Dict] = []
    try:
        with open(csv_path, "r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f, delimiter="|")
            for row in reader:
                try:
                    value_str = row["MeasurementValue"].replace(",", ".")
                    measurements.append({
                        "signal_id": row["SignalId"],
                        "timestamp": row["Ts"],
                        "value": float(value_str),
                    })
                except (KeyError, ValueError) as exc:
                    logger.warning("Skipping malformed measurement row: %s", exc)
        logger.info("Loaded %d measurements from CSV", len(measurements))
    except FileNotFoundError:
        logger.error("Measurements CSV not found at: %s", csv_path)
    return measurements


def get_measurements(signal_ids: List[str], from_date: datetime, to_date: datetime) -> List[Dict]:
    if not validate_date_range(from_date, to_date):
            raise ValueError("Invalid date range")
    
    """Return measurements for the given signal IDs within [from_date, to_date]."""
    from db.signal_db import load_signals  # local import avoids circular dependency

    unit_by_signal: Dict[str, str] = {
        s["SignalId"]: s.get("Unit", "") for s in load_signals()
    }

    signal_id_set = set(signal_ids)
    result: List[Dict] = []

    for m in _load_all_measurements():
        if m["signal_id"] not in signal_id_set:
            continue
        try:
            ts = datetime.fromisoformat(m["timestamp"])
        except ValueError:
            continue
        if from_date <= ts <= to_date:
            result.append({**m, "unit": unit_by_signal.get(m["signal_id"], "")})

    return result
