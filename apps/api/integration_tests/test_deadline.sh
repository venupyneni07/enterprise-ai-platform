#!/usr/bin/env bash
set -euo pipefail

trap 'docker compose unpause redis objectstore' EXIT
docker compose pause redis objectstore

docker compose exec -T api python - <<'PY'
import json
import time
from urllib.request import urlopen
from urllib.error import HTTPError

start = time.monotonic()

try:
    urlopen("http://127.0.0.1:8000/health/backends", timeout=10)
    raise AssertionError("Expected HTTP 503")
except HTTPError as exc:
    elapsed = time.monotonic() - start
    data = json.load(exc)

    assert exc.code == 503
    assert data["reason"] == "deadline_exceeded"
    assert 4.8 <= elapsed < 8

    print(f"PASS: HTTP 503 in {elapsed:.2f}s")
    print("PASS: Overall deadline enforced")
PY

docker compose unpause redis objectstore
trap - EXIT

docker compose exec -T api python - <<'PY'
import json
from urllib.request import urlopen

with urlopen("http://127.0.0.1:8000/health/backends", timeout=8) as response:
    assert response.status == 200
    assert all(json.load(response)["dependencies"].values())
    print("PASS: Backend recovery")
PY
