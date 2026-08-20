"""Abstract data store: uniform access to model data and precomputed artifacts."""

import abc
import pathlib


class DataStore(abc.ABC):

    @abc.abstractmethod
    def read_bytes(self, key: str) -> bytes:
        """Return the full contents of the object at ``key``."""

    @abc.abstractmethod
    def write_bytes(self, key: str, data: bytes) -> None:
        """Atomically replace the object at ``key`` with ``data``."""

    @abc.abstractmethod
    def exists(self, key: str) -> bool:
        """True when an object exists at ``key``."""

    @abc.abstractmethod
    def list(self, prefix: str) -> list[str]:
        """Keys beginning with ``prefix``."""

    @abc.abstractmethod
    def ensure_local(self, key: str) -> pathlib.Path:
        """Return a real filesystem path for ``key``.

        Native code (IRBEM) opens model files by path and cannot consume byte
        streams; every native-code data access must go through this method.
        Local stores return the path directly; remote stores download into a
        local cache and return the cached path.
        """
