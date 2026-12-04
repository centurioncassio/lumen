"""JSON-file store of completions keyed by a hash of the request (cache and recordings)."""

import hashlib
import json
import logging
import os
import tempfile
import threading
from pathlib import Path

_log = logging.getLogger(__name__)


def request_key(*parts: str) -> str:
    digest = hashlib.sha256()
    for part in parts:
        digest.update(part.encode("utf-8"))
        digest.update(b"\x00")
    return digest.hexdigest()


class ResponseStore:
    """Maps request keys to completions; persisted as one JSON object, written on each put.

    Writes are atomic (temporary file + replace). With `discard_corrupt` (disposable cache),
    an unreadable file starts the store empty instead of raising.
    """

    def __init__(self, path: Path, discard_corrupt: bool = False) -> None:
        self._path = path
        self._lock = threading.Lock()
        self._data: dict[str, str] = {}
        if path.exists():
            try:
                loaded = json.loads(path.read_text(encoding="utf-8"))
                if not isinstance(loaded, dict):
                    raise ValueError(f"Expected a JSON object in {path}")
                self._data = loaded
            except ValueError:
                if not discard_corrupt:
                    raise
                _log.warning("Discarding corrupt LLM cache file: %s", path)

    def get(self, key: str) -> str | None:
        return self._data.get(key)

    def put(self, key: str, value: str) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        with self._lock:
            self._data[key] = value
            text = json.dumps(self._data, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
            fd, tmp_name = tempfile.mkstemp(
                dir=self._path.parent, prefix=self._path.name + ".", suffix=".tmp"
            )
            try:
                with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as tmp:
                    tmp.write(text)
                os.replace(tmp_name, self._path)
            except BaseException:
                Path(tmp_name).unlink(missing_ok=True)
                raise
