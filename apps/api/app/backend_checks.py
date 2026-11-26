import asyncio
import os
from pathlib import Path

import boto3
import psycopg
import redis
from redis.retry import Retry
from redis.backoff import NoBackoff
from botocore.config import Config
from fastapi import APIRouter
from fastapi.responses import JSONResponse

from .logging_config import logger

router = APIRouter()



def read_secret(name: str) -> str:
    mode = os.environ.get("APP_SECRET_SOURCE", "file")

    if mode == "file":
        value = Path(f"/run/secrets/{name.lower()}").read_text().strip()
    elif mode == "env":
        value = os.environ[name]
    else:
        raise ValueError("Unsupported secret source")

    if not value:
        raise ValueError("Empty secret")

    return value


def postgres_ready() -> bool:
    # PostgreSQL: read-only connectivity test
    try:
        password = read_secret("POSTGRES_PASSWORD")

        with psycopg.connect(
            host=os.environ["POSTGRES_HOST"],
            port=int(os.environ["POSTGRES_PORT"]),
            dbname=os.environ["POSTGRES_DB"],
            user=os.environ["POSTGRES_USER"],
            password=password,
            connect_timeout=3,
            options="-c statement_timeout=2000",
        ) as connection:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                return cursor.fetchone() == (1,)
    except Exception as exc:
        logger.warning("dependency_failed backend=postgres error=%s", type(exc).__name__)
        return False


def check_backends():
    checks = {
        "postgres": False,
        "redis": False,
        "objectstore": False,
    }

    checks["postgres"] = postgres_ready()

    # Redis: test cache server availability
    try:
        client = redis.Redis(
            host=os.environ["REDIS_HOST"],
            port=int(os.environ["REDIS_PORT"]),
            password=read_secret("REDIS_PASSWORD"),
            socket_connect_timeout=3,
            socket_timeout=3,
            retry=Retry(NoBackoff(), 0),
        )
        checks["redis"] = bool(client.ping())
        client.close()
    except Exception as exc:
        logger.warning("dependency_failed backend=redis error=%s", type(exc).__name__)

    # S3Mock: confirm bucket exists
    try:
        endpoint = os.environ["S3_ENDPOINT_URL"]

        # Lab-only guard: never call real AWS S3.
        if endpoint not in {
            "http://objectstore:9090",
            "http://127.0.0.1:9090",
        }:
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
    except Exception as exc:
        logger.warning("dependency_failed backend=objectstore error=%s", type(exc).__name__)

    healthy = all(checks.values())

    return JSONResponse(
        status_code=200 if healthy else 503,
        content={
            "status": "ready" if healthy else "degraded",
            "dependencies": checks,
        },
    )


@router.get("/health/backends")
async def backend_health():
    try:
        return await asyncio.wait_for(
            asyncio.to_thread(check_backends),
            timeout=5.0,
        )
    except TimeoutError:
        logger.warning("backend_health_deadline_exceeded")
        return JSONResponse(
            status_code=503,
            content={
                "status": "degraded",
                "reason": "deadline_exceeded",
                "dependencies": {
                    "postgres": None,
                    "redis": None,
                    "objectstore": None,
                },
            },
        )
