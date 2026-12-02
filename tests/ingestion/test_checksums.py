from pathlib import Path

import pytest

from lumen.ingestion.checksums import ChecksumError, read_manifest, verify


def test_verify_accepts_intact_files(source_dir: Path) -> None:
    verify(source_dir, read_manifest(source_dir.parent / "manifest.sha256"))


def test_verify_rejects_corrupted_file_with_clear_message(source_dir: Path) -> None:
    manifest = read_manifest(source_dir.parent / "manifest.sha256")
    (source_dir / "orders.csv").write_text("order_id,status\no1,TAMPERED\n")

    with pytest.raises(ChecksumError, match=r"Checksum mismatch for orders\.csv"):
        verify(source_dir, manifest)


def test_verify_rejects_missing_file(source_dir: Path) -> None:
    manifest = read_manifest(source_dir.parent / "manifest.sha256")
    (source_dir / "items.csv").unlink()

    with pytest.raises(ChecksumError, match="Missing file"):
        verify(source_dir, manifest)
