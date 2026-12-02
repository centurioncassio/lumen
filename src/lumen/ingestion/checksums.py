"""SHA-256 verification of downloaded files against a versioned manifest."""

import hashlib
from pathlib import Path

_CHUNK_SIZE = 1024 * 1024


class ChecksumError(Exception):
    """Raised when a file is missing or does not match the expected checksum."""


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        while chunk := file.read(_CHUNK_SIZE):
            digest.update(chunk)
    return digest.hexdigest()


def read_manifest(manifest_path: Path) -> dict[str, str]:
    """Read a manifest in `sha256sum` format: `<hex digest>  <file name>` per line."""
    manifest: dict[str, str] = {}
    for line in manifest_path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            digest, name = line.split(maxsplit=1)
            manifest[name.strip()] = digest
    return manifest


def write_manifest(manifest_path: Path, directory: Path, file_names: list[str]) -> None:
    lines = [f"{sha256_of(directory / name)}  {name}" for name in sorted(file_names)]
    manifest_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def verify(directory: Path, manifest: dict[str, str]) -> None:
    """Verify every file listed in the manifest. Raises ChecksumError on the first problem."""
    for name, expected in sorted(manifest.items()):
        path = directory / name
        if not path.is_file():
            raise ChecksumError(f"Missing file: {path}")
        actual = sha256_of(path)
        if actual != expected:
            raise ChecksumError(
                f"Checksum mismatch for {name}: expected {expected}, got {actual}. "
                "The file is corrupted or the source changed; delete it and download again."
            )
