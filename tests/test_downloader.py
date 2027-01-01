import pytest
import requests

from src.ingestion import downloader
from src.ingestion.config import IngestionConfig


class FakeResponse:
    def __init__(self, status_code=200, chunks=(b"hello",)):
        self.status_code = status_code
        self._chunks = chunks

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"{self.status_code} error", response=self)

    def iter_content(self, chunk_size):
        yield from self._chunks


def test_download_saves_file(tmp_path, monkeypatch):
    monkeypatch.setattr(downloader.requests, "get", lambda *a, **k: FakeResponse())
    cfg = IngestionConfig(raw_dir=tmp_path)
    dest = tmp_path / "out.parquet"

    downloader.download_file("http://fake", dest, cfg)

    assert dest.read_bytes() == b"hello"
    assert not (tmp_path / "out.parquet.part").exists()


def test_skip_when_file_exists(tmp_path, monkeypatch):
    dest = tmp_path / "out.parquet"
    dest.write_bytes(b"old")

    def fail(*a, **k):
        raise AssertionError("should not download")

    monkeypatch.setattr(downloader.requests, "get", fail)
    downloader.download_file("http://fake", dest, IngestionConfig(raw_dir=tmp_path))

    assert dest.read_bytes() == b"old"


def test_retry_then_success(tmp_path, monkeypatch):
    responses = [FakeResponse(503), FakeResponse(200)]
    sleeps = []
    monkeypatch.setattr(downloader.requests, "get", lambda *a, **k: responses.pop(0))
    monkeypatch.setattr(downloader.time, "sleep", lambda s: sleeps.append(s))
    dest = tmp_path / "out.parquet"

    downloader.download_file("http://fake", dest, IngestionConfig(raw_dir=tmp_path))

    assert dest.read_bytes() == b"hello"
    assert sleeps == [1.0]


def test_no_retry_on_403(tmp_path, monkeypatch):
    calls = []

    def fake_get(*a, **k):
        calls.append(1)
        return FakeResponse(403)

    monkeypatch.setattr(downloader.requests, "get", fake_get)
    dest = tmp_path / "out.parquet"

    with pytest.raises(requests.HTTPError):
        downloader.download_file("http://fake", dest, IngestionConfig(raw_dir=tmp_path))

    assert len(calls) == 1
    assert not dest.exists()
