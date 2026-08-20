import pytest

from radiation_survey.errors import InvalidDataUriError
from radiation_survey.providers.data_store_provider import DataStoreProvider
from radiation_survey.stores.local_file_store import LocalFileStore


def test_file_uri_selects_local_store(tmp_path):
    provider = DataStoreProvider(str(tmp_path / "cache"))
    store = provider.provide(f"file://{tmp_path}")
    assert isinstance(store, LocalFileStore)


def test_bare_path_selects_local_store(tmp_path):
    provider = DataStoreProvider(str(tmp_path / "cache"))
    store = provider.provide(str(tmp_path))
    assert isinstance(store, LocalFileStore)


def test_missing_local_directory_fails_at_construction(tmp_path):
    provider = DataStoreProvider(str(tmp_path / "cache"))
    with pytest.raises(InvalidDataUriError):
        provider.provide(str(tmp_path / "does-not-exist"))


def test_unknown_scheme_rejected(tmp_path):
    provider = DataStoreProvider(str(tmp_path / "cache"))
    with pytest.raises(InvalidDataUriError):
        provider.provide("ftp://host/data")
