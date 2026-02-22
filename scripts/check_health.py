"""Smoke test: assert the /health endpoint reports all services as healthy.

Usage:
    python scripts/check_health.py [base_url]

Exits 0 on success, 1 on failure.
"""

import json
import sys
import urllib.request

BASE_URL = sys.argv[1].rstrip("/") if len(sys.argv) > 1 else "http://localhost:8000"


def main() -> None:
    url = f"{BASE_URL}/health"
    try:
        response = urllib.request.urlopen(url, timeout=10)
        data = json.loads(response.read())
    except Exception as exc:
        print(f"FAIL  Could not reach {url}: {exc}")
        sys.exit(1)

    checks = [
        ("status", data.get("status"), "ok"),
        ("checks.database", data.get("checks", {}).get("database"), "ok"),
        ("checks.redis", data.get("checks", {}).get("redis"), "ok"),
    ]

    failed = False
    for field, actual, expected in checks:
        if actual == expected:
            print(f"PASS  {field} = {actual!r}")
        else:
            print(f"FAIL  {field}: expected {expected!r}, got {actual!r}")
            failed = True

    if failed:
        print(f"\nFull response: {data}")
        sys.exit(1)

    print("\nAll health checks passed.")


if __name__ == "__main__":
    main()
