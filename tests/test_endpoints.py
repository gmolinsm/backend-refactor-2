"""Endpoint integration tests.

Run with:  pytest tests/
"""
import pytest
from fastapi.testclient import TestClient
from app import create_app

# A known signal ID that exists in data/signal.json and measurements.csv
SIGNAL_ID = "427038"
# Date range that covers data in measurements.csv (data is from ~Nov 2021)
DATE_FROM = "2021-01-01T00:00:00"
DATE_TO = "2022-01-01T00:00:00"
DATE_NO_DATA_FROM = "2000-01-01T00:00:00"
DATE_NO_DATA_TO = "2000-12-31T23:59:59"


@pytest.fixture(scope="module")
def client():
    return TestClient(create_app())


# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------

def test_health_returns_200(client):
    response = client.get("/health")
    assert response.status_code == 200


def test_health_returns_json_status_ok(client):
    response = client.get("/health")
    assert response.json() == {"status": "ok"}


# ---------------------------------------------------------------------------
# Assets
# ---------------------------------------------------------------------------

def test_get_assets_returns_200(client):
    response = client.get("/api/v1/assets")
    assert response.status_code == 200


def test_get_assets_returns_list(client):
    response = client.get("/api/v1/assets")
    data = response.json()
    assert isinstance(data, list)
    assert len(data) > 0


def test_get_assets_schema(client):
    response = client.get("/api/v1/assets")
    asset = response.json()[0]
    assert "asset_id" in asset
    assert "signals" in asset
    assert isinstance(asset["signals"], list)


# ---------------------------------------------------------------------------
# Measurements stats
# ---------------------------------------------------------------------------

def test_stats_returns_200_with_data(client):
    response = client.get(
        f"/api/v1/measurements/stats/{SIGNAL_ID}",
        params={"from": DATE_FROM, "to": DATE_TO},
    )
    assert response.status_code == 200


def test_stats_schema_with_data(client):
    response = client.get(
        f"/api/v1/measurements/stats/{SIGNAL_ID}",
        params={"from": DATE_FROM, "to": DATE_TO},
    )
    data = response.json()
    assert data["signal_id"] == SIGNAL_ID
    assert data["count"] > 0
    assert data["mean"] is not None
    assert data["min"] is not None
    assert data["max"] is not None
    assert data["median"] is not None
    assert data["std_dev"] is not None


def test_stats_returns_zero_count_when_no_data(client):
    response = client.get(
        f"/api/v1/measurements/stats/{SIGNAL_ID}",
        params={"from": DATE_NO_DATA_FROM, "to": DATE_NO_DATA_TO},
    )
    assert response.status_code == 200
    assert response.json()["count"] == 0


def test_stats_returns_400_for_inverted_date_range(client):
    response = client.get(
        f"/api/v1/measurements/stats/{SIGNAL_ID}",
        params={"from": DATE_TO, "to": DATE_FROM},
    )
    assert response.status_code == 400


def test_stats_returns_400_for_invalid_date_format(client):
    response = client.get(
        f"/api/v1/measurements/stats/{SIGNAL_ID}",
        params={"from": "not-a-date", "to": DATE_TO},
    )
    assert response.status_code == 400 or response.status_code == 422


# ---------------------------------------------------------------------------
# Legacy measurements endpoint
# ---------------------------------------------------------------------------

def test_legacy_measurements_returns_200(client):
    response = client.get(
        "/measurements",
        params={"signal_ids": SIGNAL_ID, "from": DATE_FROM, "to": DATE_TO},
    )
    assert response.status_code == 200


def test_legacy_measurements_returns_list(client):
    response = client.get(
        "/measurements",
        params={"signal_ids": SIGNAL_ID, "from": DATE_FROM, "to": DATE_TO},
    )
    data = response.json()
    assert isinstance(data, list)
    assert len(data) > 0


def test_legacy_measurements_schema(client):
    response = client.get(
        "/measurements",
        params={"signal_ids": SIGNAL_ID, "from": DATE_FROM, "to": DATE_TO},
    )
    m = response.json()[0]
    assert "signal_id" in m
    assert "timestamp" in m
    assert "value" in m


def test_legacy_measurements_returns_400_for_inverted_range(client):
    response = client.get(
        "/measurements",
        params={"signal_ids": SIGNAL_ID, "from": DATE_TO, "to": DATE_FROM},
    )
    assert response.status_code == 400


def test_legacy_measurements_limit_caps_results(client):
    unlimited = client.get(
        "/measurements",
        params={"signal_ids": SIGNAL_ID, "from": DATE_FROM, "to": DATE_TO},
    )
    limited = client.get(
        "/measurements",
        params={"signal_ids": SIGNAL_ID, "from": DATE_FROM, "to": DATE_TO, "limit": 5},
    )
    assert limited.status_code == 200
    assert len(limited.json()) == 5
    assert len(limited.json()) <= len(unlimited.json())


def test_legacy_measurements_limit_zero_is_invalid(client):
    response = client.get(
        "/measurements",
        params={"signal_ids": SIGNAL_ID, "from": DATE_FROM, "to": DATE_TO, "limit": 0},
    )
    assert response.status_code == 422


# ---------------------------------------------------------------------------
# Asset signal schema validation
# ---------------------------------------------------------------------------

def test_asset_signals_have_expected_fields(client):
    response = client.get("/api/v1/assets")
    asset = response.json()[0]
    signal = asset["signals"][0]
    for field in ("SignalGId", "SignalId", "SignalName", "AssetId", "Unit"):
        assert field in signal, f"Expected field {field!r} in signal response"
