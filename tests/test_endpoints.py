"""Endpoint integration tests.

Run with:  pytest tests/

The test suite uses an in-memory SQLite database (see tests/conftest.py).
No live PostgreSQL, Redis, or credentials are required.
"""

from core.config import get_config

# A known signal ID that exists in data/signal.json and measurements.csv
SIGNAL_ID = "427038"
# Date range that covers data in measurements.csv (data is from ~Nov 2021)
DATE_FROM = "2021-01-01T00:00:00"
DATE_TO = "2022-01-01T00:00:00"
DATE_NO_DATA_FROM = "2000-01-01T00:00:00"
DATE_NO_DATA_TO = "2000-12-31T23:59:59"

# The `client` fixture is provided by tests/conftest.py.


# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------


def test_health_returns_200(client):
    response = client.get("/health")
    assert response.status_code == 200


def test_health_returns_json_status_ok(client):
    response = client.get("/health")
    assert response.json() == {
        "status": "ok",
        "version": f"{get_config().api_version}",
        "checks": {"database": "ok", "redis": "ok"},
    }


# ---------------------------------------------------------------------------
# Authentication — /auth/token
# ---------------------------------------------------------------------------


def test_login_returns_token(client):
    """The seeded admin user can obtain a JWT."""
    response = client.post(
        "/auth/token",
        data={"username": "admin", "password": "admin"},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    assert response.status_code == 200
    body = response.json()
    assert "access_token" in body
    assert body["token_type"] == "bearer"


def test_login_wrong_password_returns_401(client):
    response = client.post(
        "/auth/token",
        data={"username": "admin", "password": "wrong"},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    assert response.status_code == 401


def test_login_unknown_user_returns_401(client):
    response = client.post(
        "/auth/token",
        data={"username": "nobody", "password": "x"},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    assert response.status_code == 401


def test_login_inactive_user_returns_400(client_no_auth):
    """An account with is_active=False is rejected with 400, not 401."""
    response = client_no_auth.post(
        "/auth/token",
        data={"username": "inactive_user", "password": "password"},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    assert response.status_code == 400


# ---------------------------------------------------------------------------
# Authentication — /auth/logout  (uses real auth stack via client_no_auth)
# ---------------------------------------------------------------------------


def _get_token(client) -> str:
    """Helper: log in as admin and return the bearer token."""
    response = client.post(
        "/auth/token",
        data={"username": "admin", "password": "admin"},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    assert response.status_code == 200
    return response.json()["access_token"]


def test_logout_returns_204(client_no_auth):
    token = _get_token(client_no_auth)
    response = client_no_auth.post(
        "/auth/logout",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 204


def test_logout_invalidates_token(client_no_auth):
    """A token cannot be used on a protected endpoint after logout."""
    token = _get_token(client_no_auth)
    client_no_auth.post(
        "/auth/logout",
        headers={"Authorization": f"Bearer {token}"},
    )
    response = client_no_auth.get(
        "/api/v1/assets",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 401


def test_valid_token_grants_access_to_protected_endpoint(client_no_auth):
    """End-to-end: login → use real token → protected endpoint returns 200."""
    token = _get_token(client_no_auth)
    response = client_no_auth.get(
        "/api/v1/assets",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    assert isinstance(response.json(), list)


# ---------------------------------------------------------------------------
# Auth enforcement — protected endpoints reject unauthenticated requests
# ---------------------------------------------------------------------------


def test_assets_requires_auth(client_no_auth):
    response = client_no_auth.get("/api/v1/assets")
    assert response.status_code == 401


def test_stats_requires_auth(client_no_auth):
    response = client_no_auth.get(
        f"/api/v1/measurements/stats/{SIGNAL_ID}",
        params={"from": DATE_FROM, "to": DATE_TO},
    )
    assert response.status_code == 401


def test_legacy_measurements_requires_auth(client_no_auth):
    response = client_no_auth.get(
        "/measurements",
        params={"signal_ids": SIGNAL_ID, "from": DATE_FROM, "to": DATE_TO},
    )
    assert response.status_code == 401


# ---------------------------------------------------------------------------
# Assets  (auth dependency overridden in conftest — no token required)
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


def test_asset_signals_have_expected_fields(client):
    response = client.get("/api/v1/assets")
    asset = response.json()[0]
    signal = asset["signals"][0]
    for field in ("SignalGId", "SignalId", "SignalName", "AssetId", "Unit"):
        assert field in signal, f"Expected field {field!r} in signal response"


def test_get_assets_limit_caps_results(client):
    all_assets = client.get("/api/v1/assets")
    limited = client.get("/api/v1/assets", params={"limit": 1})
    assert limited.status_code == 200
    assert len(limited.json()) == 1
    assert len(limited.json()) <= len(all_assets.json())


def test_get_assets_offset_skips_records(client):
    all_assets = client.get("/api/v1/assets").json()
    offset_assets = client.get("/api/v1/assets", params={"offset": 1}).json()
    assert len(offset_assets) == len(all_assets) - 1
    assert offset_assets[0]["asset_id"] == all_assets[1]["asset_id"]


def test_get_assets_limit_zero_is_invalid(client):
    response = client.get("/api/v1/assets", params={"limit": 0})
    assert response.status_code == 422


def test_get_assets_negative_offset_is_invalid(client):
    response = client.get("/api/v1/assets", params={"offset": -1})
    assert response.status_code == 422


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
    assert response.status_code in (400, 422)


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


def test_legacy_measurements_offset_skips_records(client):
    all_measurements = client.get(
        "/measurements",
        params={"signal_ids": SIGNAL_ID, "from": DATE_FROM, "to": DATE_TO},
    ).json()
    offset_measurements = client.get(
        "/measurements",
        params={"signal_ids": SIGNAL_ID, "from": DATE_FROM, "to": DATE_TO, "offset": 1},
    ).json()
    assert len(offset_measurements) == len(all_measurements) - 1
    assert offset_measurements[0]["timestamp"] == all_measurements[1]["timestamp"]


def test_legacy_measurements_limit_zero_is_invalid(client):
    response = client.get(
        "/measurements",
        params={"signal_ids": SIGNAL_ID, "from": DATE_FROM, "to": DATE_TO, "limit": 0},
    )
    assert response.status_code == 422


def test_legacy_measurements_negative_offset_is_invalid(client):
    response = client.get(
        "/measurements",
        params={"signal_ids": SIGNAL_ID, "from": DATE_FROM, "to": DATE_TO, "offset": -1},
    )
    assert response.status_code == 422


def test_legacy_measurements_accepts_multiple_signal_ids(client):
    """Comma-separated signal IDs are all queried."""
    response = client.get(
        "/measurements",
        params={
            "signal_ids": f"{SIGNAL_ID},000000",
            "from": DATE_FROM,
            "to": DATE_TO,
        },
    )
    assert response.status_code == 200
    assert isinstance(response.json(), list)


# ---------------------------------------------------------------------------
# Measurements stats — edge cases
# ---------------------------------------------------------------------------


def test_stats_unknown_signal_returns_zero_count(client):
    """A signal that doesn't exist should return count=0 with null stats."""
    response = client.get(
        "/api/v1/measurements/stats/nonexistent_signal",
        params={"from": DATE_FROM, "to": DATE_TO},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["count"] == 0
    assert data["mean"] is None
