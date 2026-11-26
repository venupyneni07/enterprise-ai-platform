import os
import unittest
import redis
from uuid import uuid4
from pathlib import Path
from redis.retry import Retry
from redis.backoff import NoBackoff


class TestRedisIntegration(unittest.TestCase):

    def setUp(self):
        self.client = redis.Redis(
            host=os.environ["REDIS_HOST"],
            port=int(os.environ["REDIS_PORT"]),
            password=Path(
                "/run/secrets/redis_password"
            ).read_text().strip(),
            socket_connect_timeout=3,
            socket_timeout=3,
            retry=Retry(NoBackoff(), 0),
            decode_responses=True,
        )
        self.addCleanup(self.client.close)

    def test_authenticated_ping(self):
        self.assertTrue(self.client.ping())

    def test_cache_roundtrip_and_ttl(self):
        key = f"day19:integration:{uuid4().hex}"
        self.addCleanup(self.client.delete, key)

        self.assertTrue(self.client.set(key, "test-value", ex=60))
        self.assertEqual(self.client.get(key), "test-value")
        self.assertTrue(0 < self.client.ttl(key) <= 60)


if __name__ == "__main__":
    unittest.main(verbosity=2)
