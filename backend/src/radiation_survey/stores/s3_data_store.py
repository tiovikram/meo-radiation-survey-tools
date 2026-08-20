"""Data store backed by S3, with a composed local cache for ensure_local.

The cache is scratch, never authoritative: a crashed or rescheduled pod
re-pulls from S3 on first use and is otherwise identical to its predecessor.
Downloads are verified by content length and landed with an atomic rename via
the composed LocalFileStore, so a truncated transfer can never be mistaken
for a valid model file.
"""

import pathlib

from radiation_survey.errors import DataFileMissingError, DataIntegrityError
from radiation_survey.stores.data_store import DataStore
from radiation_survey.stores.local_file_store import LocalFileStore


class S3DataStore(DataStore):

    def __init__(self, client, bucket: str, prefix: str, cache: LocalFileStore):
        self._client = client
        self._bucket = bucket
        self._prefix = prefix.strip("/")
        self._cache = cache

    def _object_key(self, key: str) -> str:
        return f"{self._prefix}/{key}" if self._prefix else key

    def read_bytes(self, key: str) -> bytes:
        try:
            response = self._client.get_object(
                Bucket=self._bucket, Key=self._object_key(key)
            )
        except self._client.exceptions.NoSuchKey as error:
            raise DataFileMissingError(
                f"s3://{self._bucket}/{self._object_key(key)} does not exist"
            ) from error
        body = response["Body"].read()
        expected = response.get("ContentLength")
        if expected is not None and len(body) != expected:
            raise DataIntegrityError(
                f"s3://{self._bucket}/{self._object_key(key)}: read "
                f"{len(body)} bytes, expected {expected}"
            )
        return body

    def write_bytes(self, key: str, data: bytes) -> None:
        self._client.put_object(
            Bucket=self._bucket, Key=self._object_key(key), Body=data
        )

    def exists(self, key: str) -> bool:
        try:
            self._client.head_object(Bucket=self._bucket, Key=self._object_key(key))
            return True
        except self._client.exceptions.ClientError:
            return False

    def list(self, prefix: str) -> list[str]:
        paginator = self._client.get_paginator("list_objects_v2")
        full_prefix = self._object_key(prefix)
        keys = []
        for page in paginator.paginate(Bucket=self._bucket, Prefix=full_prefix):
            for entry in page.get("Contents", []):
                key = entry["Key"]
                if self._prefix:
                    key = key[len(self._prefix) + 1 :]
                keys.append(key)
        return keys

    def ensure_local(self, key: str) -> pathlib.Path:
        # Cache hit is a stat -- no S3 round trip. A pod touches the same
        # handful of model files for its whole life, so this is the hot path.
        if self._cache.exists(key):
            return self._cache.ensure_local(key)
        self._cache.write_bytes(key, self.read_bytes(key))
        return self._cache.ensure_local(key)
