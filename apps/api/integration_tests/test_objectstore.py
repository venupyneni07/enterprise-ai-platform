import os
import unittest
import boto3
from uuid import uuid4
from botocore.config import Config


class TestObjectStoreIntegration(unittest.TestCase):

    def setUp(self):
        endpoint = os.environ["S3_ENDPOINT_URL"]
        self.assertEqual(endpoint, "http://objectstore:9090")

        self.bucket = os.environ["S3_BUCKET"]
        self.s3 = boto3.client(
            "s3",
            endpoint_url=endpoint,
            aws_access_key_id="s3mock",
            aws_secret_access_key="s3mock",
            region_name="us-east-1",
            config=Config(
                connect_timeout=3,
                read_timeout=3,
                retries={"max_attempts": 0},
                s3={"addressing_style": "path"},
            ),
        )
        self.addCleanup(self.s3.close)

    def test_bucket_available(self):
        response = self.s3.head_bucket(Bucket=self.bucket)
        self.assertEqual(
            response["ResponseMetadata"]["HTTPStatusCode"], 200
        )

    def test_document_roundtrip(self):
        key = f"day19/integration/{uuid4().hex}.txt"
        content = b"Enterprise AI Platform integration test"

        self.addCleanup(
            self.s3.delete_object,
            Bucket=self.bucket,
            Key=key,
        )

        self.s3.put_object(
            Bucket=self.bucket, Key=key, Body=content
        )

        body = self.s3.get_object(
            Bucket=self.bucket, Key=key
        )["Body"]

        try:
            self.assertEqual(body.read(), content)
        finally:
            body.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
