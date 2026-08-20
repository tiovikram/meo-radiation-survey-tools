import pytest

from radiation_survey.errors import DataFileMissingError, DataIntegrityError
from radiation_survey.stores.local_file_store import LocalFileStore
from radiation_survey.stores.s3_data_store import S3DataStore
from test_utils.fake_s3_client import FakeS3Client


def make_store(tmp_path):
    client = FakeS3Client()
    cache = LocalFileStore(tmp_path)
    store = S3DataStore(client, bucket="b", prefix="radsurvey", cache=cache)
    return client, store


def test_read_prefixes_keys(tmp_path):
    client, store = make_store(tmp_path)
    client.objects["radsurvey/esp/table.json"] = b"{}"
    assert store.read_bytes("esp/table.json") == b"{}"


def test_read_missing_raises(tmp_path):
    _, store = make_store(tmp_path)
    with pytest.raises(DataFileMissingError):
        store.read_bytes("nope")


def test_truncated_transfer_is_detected(tmp_path):
    client, store = make_store(tmp_path)
    client.objects["radsurvey/model.asc"] = b"0123456789"
    client.truncate_next_read_to = 4
    with pytest.raises(DataIntegrityError):
        store.read_bytes("model.asc")


def test_ensure_local_downloads_once_then_stats(tmp_path):
    client, store = make_store(tmp_path)
    client.objects["radsurvey/model.asc"] = b"data"
    path_first = store.ensure_local("model.asc")
    path_second = store.ensure_local("model.asc")
    assert path_first == path_second
    assert path_first.read_bytes() == b"data"
    assert client.get_count == 1  # second call was a pure cache stat


def test_ensure_local_repulls_after_cache_loss(tmp_path):
    client, store = make_store(tmp_path)
    client.objects["radsurvey/model.asc"] = b"data"
    path = store.ensure_local("model.asc")
    path.unlink()  # simulate pod restart with empty emptyDir
    path_again = store.ensure_local("model.asc")
    assert path_again.read_bytes() == b"data"
    assert client.get_count == 2


def test_list_strips_prefix(tmp_path):
    client, store = make_store(tmp_path)
    client.objects["radsurvey/artifacts/a.json"] = b"1"
    client.objects["radsurvey/artifacts/b.json"] = b"2"
    assert store.list("artifacts") == ["artifacts/a.json", "artifacts/b.json"]
