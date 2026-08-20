import pathlib

import pytest

from radiation_survey.errors import DataFileMissingError
from radiation_survey.stores.local_file_store import LocalFileStore


def test_write_then_read_round_trip(tmp_path):
    store = LocalFileStore(tmp_path)
    store.write_bytes("a/b/file.json", b"{}")
    assert store.read_bytes("a/b/file.json") == b"{}"
    assert store.exists("a/b/file.json")


def test_read_missing_raises(tmp_path):
    store = LocalFileStore(tmp_path)
    with pytest.raises(DataFileMissingError):
        store.read_bytes("absent.bin")


def test_ensure_local_returns_real_path(tmp_path):
    store = LocalFileStore(tmp_path)
    store.write_bytes("m/data.asc", b"x" * 10)
    path = store.ensure_local("m/data.asc")
    assert isinstance(path, pathlib.Path)
    assert path.read_bytes() == b"x" * 10


def test_write_replaces_atomically(tmp_path):
    store = LocalFileStore(tmp_path)
    store.write_bytes("f", b"old")
    store.write_bytes("f", b"new")
    assert store.read_bytes("f") == b"new"
    # no temp files left behind
    assert [p.name for p in tmp_path.iterdir()] == ["f"]


def test_key_escape_is_rejected(tmp_path):
    store = LocalFileStore(tmp_path)
    with pytest.raises(DataFileMissingError):
        store.read_bytes("../outside")


def test_list_by_prefix(tmp_path):
    store = LocalFileStore(tmp_path)
    store.write_bytes("artifacts/a.json", b"1")
    store.write_bytes("artifacts/b.json", b"2")
    store.write_bytes("esp/c.json", b"3")
    assert store.list("artifacts") == ["artifacts/a.json", "artifacts/b.json"]
