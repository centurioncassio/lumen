"""Obtain the marts database for the demo from the pinned GitHub Release (ADR-0009).

The download goes to a temporary file, is checked against the sha256 pinned in git, and
only then is moved into place: a bad or partial download never becomes the database.
"""

import json
import os
import tempfile
import urllib.request
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Final

from lumen.ingestion.checksums import ChecksumError, sha256_of
from lumen.release.export import PIN_PATH, MartsRelease, read_pin

DEFAULT_REPO: Final = "centurioncassio/lumen"
_API: Final = "https://api.github.com"
_TIMEOUT_S: Final = 120.0

# Fetches `url` with `headers` and returns the response body.
Fetch = Callable[[str, dict[str, str]], bytes]


def _urllib_fetch(url: str, headers: dict[str, str]) -> bytes:
    request = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(request, timeout=_TIMEOUT_S) as response:
        body: bytes = response.read()
        return body


def _headers(token: str | None, accept: str) -> dict[str, str]:
    headers = {"Accept": accept, "X-GitHub-Api-Version": "2022-11-28"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def download_asset(release: MartsRelease, repo: str, token: str | None, fetch: Fetch) -> bytes:
    """Asset bytes via the REST API, which also serves private repositories given a token."""
    meta = json.loads(
        fetch(
            f"{_API}/repos/{repo}/releases/tags/{release.tag}",
            _headers(token, "application/vnd.github+json"),
        )
    )
    asset = next((a for a in meta.get("assets", []) if a.get("name") == release.asset), None)
    if asset is None:
        raise FileNotFoundError(f"asset {release.asset!r} not found in release {release.tag!r}")
    return fetch(
        f"{_API}/repos/{repo}/releases/assets/{asset['id']}",
        _headers(token, "application/octet-stream"),
    )


def ensure_database(
    path: Path,
    *,
    pin_path: Path = PIN_PATH,
    env: Mapping[str, str] | None = None,
    fetch: Fetch = _urllib_fetch,
) -> bool:
    """Download the pinned marts database to `path` when it is missing.

    Returns True when a download happened. Raises ChecksumError on a mismatch, leaving
    no file at `path`. Optional env: LUMEN_RELEASE_REPO, GITHUB_TOKEN (private repo).
    """
    if path.exists():
        return False
    env = os.environ if env is None else env
    release = read_pin(pin_path)
    data = download_asset(
        release, env.get("LUMEN_RELEASE_REPO", DEFAULT_REPO), env.get("GITHUB_TOKEN"), fetch
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    # A unique temporary file per call: concurrent cold starts never share a partial file.
    with tempfile.NamedTemporaryFile(
        dir=path.parent, prefix=path.name + ".", suffix=".part", delete=False
    ) as handle:
        partial = Path(handle.name)
    try:
        partial.write_bytes(data)
        actual = sha256_of(partial)
        if actual != release.sha256:
            raise ChecksumError(
                f"{release.asset}: expected sha256 {release.sha256}, got {actual}; not opened"
            )
        partial.replace(path)
    except BaseException:
        partial.unlink(missing_ok=True)
        raise
    return True
