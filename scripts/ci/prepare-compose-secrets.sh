#!/usr/bin/env bash
set -euo pipefail

# Allow execution only on GitHub Actions.
test "${GITHUB_ACTIONS:-}" = "true"
test ! -e .secrets

umask 077
mkdir .secrets

python3 - <<'PY'
import secrets
import hashlib
from pathlib import Path

directory = Path(".secrets")

postgres_password = secrets.token_hex(32)
redis_password = secrets.token_hex(32)

(directory / "postgres_password").write_text(postgres_password)
(directory / "redis_password").write_text(redis_password)

password_hash = hashlib.sha256(redis_password.encode()).hexdigest()

(directory / "redis_acl").write_text(
    f"user default on #{password_hash} ~* &* +@all\n"
)
PY

sudo chgrp 10001 .secrets/postgres_password .secrets/redis_password
chmod 0640 .secrets/postgres_password .secrets/redis_password

redis_uid=$(docker run --rm --entrypoint id redis:7-alpine -u redis)
chmod 0400 .secrets/redis_acl
sudo chown "$redis_uid" .secrets/redis_acl

echo "PASS: Temporary CI credentials prepared"
