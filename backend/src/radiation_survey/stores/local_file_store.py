"""Data store backed by a local directory."""

import os
import pathlib
import tempfile

from radiation_survey.errors import DataFileMissingError
from radiation_survey.stores.data_store import DataStore


class LocalFileStore(DataStore):

    def __init__(self, root: pathlib.Path):
        self._root = root

    def _path(self, key: str) -> pathlib.Path:
        path = (self._root / key).resolve()
        if not path.is_relative_to(self._root.resolve()):
            raise DataFileMissingError(f"Key escapes store root: {key}")
        return path

    def read_bytes(self, key: str) -> bytes:
        path = self._path(key)
        if not path.is_file():
            raise DataFileMissingError(f"No data file at {path}")
        return path.read_bytes()

    def write_bytes(self, key: str, data: bytes) -> None:
        path = self._path(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        # Write-then-rename so a crash can never leave a truncated file that a
        # later existence check would accept.
        fd, tmp_name = tempfile.mkstemp(dir=path.parent, prefix=".tmp-")
        try:
            with os.fdopen(fd, "wb") as handle:
                handle.write(data)
            os.replace(tmp_name, path)
        except BaseException:
            os.unlink(tmp_name)
            raise

    def exists(self, key: str) -> bool:
        return self._path(key).is_file()

    def list(self, prefix: str) -> list[str]:
        base = self._root.resolve()
        results = []
        prefix_path = self._path(prefix) if prefix else base
        search_root = prefix_path if prefix_path.is_dir() else prefix_path.parent
        if not search_root.is_dir():
            return []
        for path in sorted(search_root.rglob("*")):
            if path.is_file():
                key = str(path.relative_to(base))
                if key.startswith(prefix):
                    results.append(key)
        return results

    def ensure_local(self, key: str) -> pathlib.Path:
        path = self._path(key)
        if not path.is_file():
            raise DataFileMissingError(f"No data file at {path}")
        return path
