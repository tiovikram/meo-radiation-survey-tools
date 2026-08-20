"""Selects the DataStore implementation from the configured data URI."""

import pathlib
import urllib.parse

from radiation_survey.errors import InvalidDataUriError
from radiation_survey.stores.data_store import DataStore
from radiation_survey.stores.local_file_store import LocalFileStore
from radiation_survey.stores.s3_data_store import S3DataStore


class DataStoreProvider:

    def __init__(self, local_cache_directory: str):
        self._local_cache_directory = local_cache_directory

    def provide(self, data_uri: str) -> DataStore:
        parsed = urllib.parse.urlparse(data_uri)
        if parsed.scheme in ("", "file"):
            root = pathlib.Path(parsed.path if parsed.scheme else data_uri)
            if not root.is_dir():
                raise InvalidDataUriError(
                    f"Local data directory does not exist: {root}"
                )
            return LocalFileStore(root)
        if parsed.scheme == "s3":
            import boto3

            cache_root = pathlib.Path(self._local_cache_directory)
            cache_root.mkdir(parents=True, exist_ok=True)
            return S3DataStore(
                client=boto3.client("s3"),
                bucket=parsed.netloc,
                prefix=parsed.path.lstrip("/"),
                cache=LocalFileStore(cache_root),
            )
        raise InvalidDataUriError(
            f"Unsupported data URI scheme '{parsed.scheme}' in {data_uri!r}; "
            "use a local path, file://, or s3://bucket/prefix"
        )
