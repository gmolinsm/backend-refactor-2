"""Database seeding — imports data from the original CSV / JSON files.

This runs once at startup when the tables are empty.  Re-running is a no-op.
"""

import csv
import json
import logging
import os
from datetime import datetime

from sqlalchemy.orm import Session

from auth.password import hash_password
from db.models import Asset, Measurement, Signal, User

logger = logging.getLogger(__name__)

_DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")
_ASSETS_PATH = os.path.join(_DATA_DIR, "assets.json")
_SIGNALS_PATH = os.path.join(_DATA_DIR, "signal.json")
_MEASUREMENTS_PATH = os.path.join(_DATA_DIR, "measurements.csv")

# Batch size for bulk-inserting measurements
_BATCH_SIZE = 1_000


def seed_database(db: Session) -> None:
    """Seed all tables from the static data files.  Skips if already populated."""
    if db.query(Asset).count() > 0:
        logger.info("Database already seeded — skipping.")
        return

    logger.info("Seeding database from data files …")
    _seed_assets(db)
    _seed_signals(db)
    _seed_measurements(db)
    _seed_default_user(db)
    logger.info("Database seeding complete.")


# ---------------------------------------------------------------------------
# Private helpers
# ---------------------------------------------------------------------------


def _seed_assets(db: Session) -> None:
    with open(_ASSETS_PATH) as fh:
        raw = json.load(fh)

    for item in raw:
        db.add(
            Asset(
                id=item["AssetID"],
                latitude=float(item.get("Latitude", 0)),
                longitude=float(item.get("Longitude", 0)),
                description=item.get("descri"),
            )
        )
    db.commit()
    logger.info("Seeded %d assets.", len(raw))


def _seed_signals(db: Session) -> None:
    with open(_SIGNALS_PATH) as fh:
        raw = json.load(fh)

    for item in raw:
        db.add(
            Signal(
                id=item["SignalId"],
                gid=item["SignalGId"],
                name=item["SignalName"],
                asset_id=item["AssetId"],
                unit=item.get("Unit"),
            )
        )
    db.commit()
    logger.info("Seeded %d signals.", len(raw))


def _seed_measurements(db: Session) -> None:
    count = 0
    batch: list[Measurement] = []

    with open(_MEASUREMENTS_PATH, encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh, delimiter="|")
        for row in reader:
            try:
                value = float(row["MeasurementValue"].replace(",", "."))
                ts = datetime.fromisoformat(row["Ts"])
            except (KeyError, ValueError) as exc:
                logger.warning("Skipping malformed measurement row: %s", exc)
                continue

            batch.append(Measurement(signal_id=row["SignalId"], timestamp=ts, value=value))
            count += 1

            if len(batch) >= _BATCH_SIZE:
                db.bulk_save_objects(batch)
                db.commit()
                batch = []

    if batch:
        db.bulk_save_objects(batch)
        db.commit()

    logger.info("Seeded %d measurements.", count)


def _seed_default_user(db: Session) -> None:
    if db.query(User).count() > 0:
        return

    db.add(
        User(
            username="admin",
            hashed_password=hash_password("admin"),
            is_active=True,
        )
    )
    db.commit()
    logger.info("Created default user: admin / admin  (change the password!)")


# ---------------------------------------------------------------------------
# Script entry point — called from Docker before uvicorn starts
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import logging as _logging

    _logging.basicConfig(level=_logging.INFO, format="%(asctime)s %(levelname)s: %(message)s")

    from db.base import Base
    from db.models import Asset, Measurement, Signal, User  # noqa: F401 — register models
    from db.session import setup_engine

    _engine, _session_factory = setup_engine()
    Base.metadata.create_all(bind=_engine)

    _db = _session_factory()
    try:
        seed_database(_db)
    finally:
        _db.close()
