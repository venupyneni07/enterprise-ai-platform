#!/usr/bin/env bash
set -euo pipefail

check_health() {
    docker compose exec -T api python - "$1" <<'PY'
import sys
import json
from urllib.request import urlopen
from urllib.error import HTTPError

healthy = sys.argv[1] == "healthy"

for path, expected in [
    ("/health/live", 200),
    ("/health/ready", 200),
    ("/health/backends", 200 if healthy else 503),
]:
    try:
        response = urlopen(
            "http://127.0.0.1:8000" + path, timeout=10
        )
    except HTTPError as exc:
        response = exc

    with response:
        assert response.status == expected

        if path == "/health/backends":
            dependencies = json.load(response)["dependencies"]
            assert dependencies == {
                "postgres": True,
                "redis": healthy,
                "objectstore": True,
            }

        print(f"PASS: {path} HTTP {expected}")
PY
}

check_health healthy

trap 'docker compose unpause redis' EXIT
docker compose pause redis

check_health degraded

docker compose unpause redis
trap - EXIT

check_health healthy
echo "PASS: Redis failure and recovery test"
