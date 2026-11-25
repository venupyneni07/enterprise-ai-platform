import os
from pathlib import Path

import boto3
import psycopg
import redis
from botocore.config import Config
from fastapi import APIRouter
from fastapi.responses import JSONResponse

router = APIRouter()


@router.get("/health/backends")
def backend_health():
    checks = {
        "postgres": False,
        "redis": False,
        "objectstore": False,
    }

    # PostgreSQL: read-only connectivity test
    try:
        password = Path(
            "/run/secrets/postgres_password"
        ).read_text().strip()

        with psycopg.connect(
            host=os.environ["POSTGRES_HOST"],
            port=int(os.environ["POSTGRES_PORT"]),
            dbname=os.environ["POSTGRES_DB"],
            user=os.environ["POSTGRES_USER"],
            password=password,
            connect_timeout=3,
        ) as connection:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                checks["postgres"] = cursor.fetchone() == (1,)
    except Exception:
        pass

    # Redis: test cache server availability
    try:
        client = redis.Redis(
            host=os.environ["REDIS_HOST"],
            port=int(os.environ["REDIS_PORT"]),
            password=Path("/run/secrets/redis_password").read_text().strip(),
            socket_connect_timeout=3,
            socket_timeout=3,
        )
        checks["redis"] = bool(client.ping())
        client.close()
    except Exception:
        pass

    # S3Mock: confirm bucket exists
    try:
        endpoint = os.environ["S3_ENDPOINT_URL"]

        # Lab-only guard: never call real AWS S3.
        if endpoint != "http://objectstore:9090":
            raise ValueError("Unexpected S3 endpoint")

        s3 = boto3.client(
            "s3",
            endpoint_url=endpoint,
            aws_access_key_id="s3mock",
            aws_secret_access_key="s3mock",
            region_name="us-east-1",
            config=Config(
                s3={"addressing_style": "path"},
                connect_timeout=3,
                read_timeout=3,
                retries={"max_attempts": 0},
            ),
        )

        s3.head_bucket(Bucket=os.environ["S3_BUCKET"])
        checks["objectstore"] = True
    except Exception:
        pass

    healthy = all(checks.values())

    return JSONResponse(
        status_code=200 if healthy else 503,
        content={
            "status": "ready" if healthy else "degraded",
            "dependencies": checks,
        },
    )
