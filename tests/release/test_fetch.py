"""Pinned release download with a stub fetcher: checksum gate, private-repo token."""

import hashlib
import json
from pathlib import Path

import pytest

from lumen.ingestion.checksums import ChecksumError
from lumen.release.export import MartsRelease, write_pin
from lumen.release.fetch import ensure_database

PAYLOAD = b"duckdb bytes"


class _Stub:
    def __init__(self, asset: bytes) -> None:
        self.asset = asset
        self.calls: list[tuple[str, dict[str, str]]] = []

    def __call__(self, url: str, headers: dict[str, str]) -> bytes:
        self.calls.append((url, headers))
        if url.endswith("/releases/tags/marts-x"):
            return json.dumps({"assets": [{"name": "lumen_marts.duckdb", "id": 7}]}).encode()
        assert url.endswith("/releases/assets/7")
        return self.asset


@pytest.fixture
def pin(tmp_path: Path) -> Path:
    path = tmp_path / "pin.json"
    digest = hashlib.sha256(PAYLOAD).hexdigest()
    write_pin(MartsRelease("marts-x", "lumen_marts.duckdb", digest, len(PAYLOAD)), path)
    return path


def test_downloads_when_missing_and_checksum_matches(tmp_path: Path, pin: Path) -> None:
    target = tmp_path / "data" / "lumen.duckdb"
    stub = _Stub(PAYLOAD)

    assert ensure_database(target, pin_path=pin, env={"GITHUB_TOKEN": "t"}, fetch=stub)
    assert target.read_bytes() == PAYLOAD
    assert all(h["Authorization"] == "Bearer t" for _, h in stub.calls)
    assert stub.calls[1][1]["Accept"] == "application/octet-stream"
    assert "/repos/centurioncassio/lumen/" in stub.calls[0][0]


def test_wrong_checksum_raises_and_leaves_no_database(tmp_path: Path, pin: Path) -> None:
    target = tmp_path / "lumen.duckdb"

    with pytest.raises(ChecksumError, match="not opened"):
        ensure_database(target, pin_path=pin, env={}, fetch=_Stub(b"tampered"))
    assert not target.exists()
    assert list(tmp_path.glob("*.part")) == []


def test_write_failure_leaves_no_partial_file(
    tmp_path: Path, pin: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def disk_full(self: Path, data: bytes) -> int:
        raise OSError("disk full")

    monkeypatch.setattr(Path, "write_bytes", disk_full)

    with pytest.raises(OSError, match="disk full"):
        ensure_database(tmp_path / "lumen.duckdb", pin_path=pin, env={}, fetch=_Stub(PAYLOAD))
    assert list(tmp_path.iterdir()) == [pin]


def test_existing_database_is_not_downloaded(tmp_path: Path, pin: Path) -> None:
    target = tmp_path / "lumen.duckdb"
    target.write_bytes(b"local")
    stub = _Stub(PAYLOAD)

    assert not ensure_database(target, pin_path=pin, env={}, fetch=stub)
    assert stub.calls == [] and target.read_bytes() == b"local"


def test_public_repo_needs_no_token(tmp_path: Path, pin: Path) -> None:
    stub = _Stub(PAYLOAD)

    ensure_database(tmp_path / "db", pin_path=pin, env={"LUMEN_RELEASE_REPO": "o/r"}, fetch=stub)

    assert all("Authorization" not in h for _, h in stub.calls)
    assert "/repos/o/r/" in stub.calls[0][0]


def test_missing_asset_is_an_error(tmp_path: Path, pin: Path) -> None:
    def no_assets(url: str, headers: dict[str, str]) -> bytes:
        return b'{"assets": []}'

    with pytest.raises(FileNotFoundError):
        ensure_database(tmp_path / "db", pin_path=pin, env={}, fetch=no_assets)
