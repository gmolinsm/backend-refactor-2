"""SQLAlchemy ORM models — one class per database table."""
from sqlalchemy import (
    BigInteger,
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
)
from sqlalchemy.orm import relationship

from db.base import Base


class Asset(Base):
    __tablename__ = "assets"

    id = Column(String, primary_key=True)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    description = Column(String, nullable=True)

    signals = relationship("Signal", back_populates="asset")


class Signal(Base):
    __tablename__ = "signals"

    id = Column(String, primary_key=True)          # SignalId
    gid = Column(String, nullable=False)            # SignalGId (UUID stored as string)
    name = Column(String, nullable=False)           # SignalName
    asset_id = Column(String, ForeignKey("assets.id"), nullable=False, index=True)
    unit = Column(String, nullable=True)

    asset = relationship("Asset", back_populates="signals")
    measurements = relationship("Measurement", back_populates="signal")


class Measurement(Base):
    __tablename__ = "measurements"

    # BigInteger on PostgreSQL (BIGSERIAL); Integer on SQLite (INTEGER PRIMARY KEY,
    # the only type SQLite auto-increments without an explicit value).
    id = Column(BigInteger().with_variant(Integer(), "sqlite"), primary_key=True, autoincrement=True)
    signal_id = Column(String, ForeignKey("signals.id"), nullable=False, index=True)
    timestamp = Column(DateTime, nullable=False, index=True)
    value = Column(Float, nullable=False)

    signal = relationship("Signal", back_populates="measurements")


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String, unique=True, nullable=False, index=True)
    hashed_password = Column(String, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
