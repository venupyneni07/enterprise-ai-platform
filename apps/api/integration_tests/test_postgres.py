import os
import unittest
import psycopg
from pathlib import Path
from urllib.request import urlopen


class TestPostgresIntegration(unittest.TestCase):

    def test_readiness(self):
        with urlopen(
            "http://127.0.0.1:8000/health/ready",
            timeout=8,
        ) as response:
            self.assertEqual(response.status, 200)

    def test_database_roundtrip(self):
        with psycopg.connect(
            host=os.environ["POSTGRES_HOST"],
            port=int(os.environ["POSTGRES_PORT"]),
            dbname=os.environ["POSTGRES_DB"],
            user=os.environ["POSTGRES_USER"],
            password=Path(
                "/run/secrets/postgres_password"
            ).read_text().strip(),
            connect_timeout=3,
            options="-c statement_timeout=2000",
        ) as conn:
            try:
                conn.execute(
                    "CREATE TEMP TABLE integration_test (value TEXT)"
                )
                conn.execute(
                    "INSERT INTO integration_test VALUES (%s)",
                    ("day19-test",),
                )
                row = conn.execute(
                    "SELECT value FROM integration_test"
                ).fetchone()

                self.assertEqual(row, ("day19-test",))
            finally:
                conn.rollback()


if __name__ == "__main__":
    unittest.main(verbosity=2)
