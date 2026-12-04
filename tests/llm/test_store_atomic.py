"""ResponseStore: atomic writes, concurrent puts and corrupt-cache handling."""

import json
import logging
import os
import threading
from pathlib import Path
from typing import Any

import pytest

from lumen.llm.factory import build_hybrid, build_provider
from lumen.llm.store import ResponseStore


def _env(tmp_path: Path, provider: str, cache: Path) -> dict[str, str]:
    return {
        "LUMEN_LLM_PROVIDER": provider,
        "LUMEN_LLM_RECORDINGS": str(tmp_path / "rec.json"),
        "LUMEN_LLM_CACHE_PATH": str(cache),
        "GEMINI_API_KEY": "k",
        "GEMINI_MODEL": "m",
    }


def test_truncated_cache_does_not_break_build_hybrid(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    cache = tmp_path / "cache.json"
    cache.write_text('{"a": "b', encoding="utf-8")

    with caplog.at_level(logging.WARNING):
        hybrid = build_hybrid(_env(tmp_path, "hybrid", cache))

    assert hybrid is not None and hybrid.real is not None
    assert str(cache) in caplog.text


def test_truncated_cache_does_not_break_build_provider(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    cache = tmp_path / "cache.json"
    cache.write_text("{", encoding="utf-8")

    with caplog.at_level(logging.WARNING):
        provider = build_provider(_env(tmp_path, "gemini", cache))

    assert provider is not None
    assert str(cache) in caplog.text


def test_truncated_recordings_still_raise(tmp_path: Path) -> None:
    rec = tmp_path / "rec.json"
    rec.write_text('{"a": "b', encoding="utf-8")

    with pytest.raises(json.JSONDecodeError):
        ResponseStore(rec)


def test_failed_write_keeps_old_file_and_leaves_no_tmp(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "s.json"
    store = ResponseStore(path)
    store.put("a", "1")
    before = path.read_text(encoding="utf-8")

    def boom(*args: Any, **kwargs: Any) -> None:
        raise OSError("replace failed")

    monkeypatch.setattr(os, "replace", boom)
    with pytest.raises(OSError):
        store.put("b", "2")

    assert path.read_text(encoding="utf-8") == before
    assert json.loads(before) == {"a": "1"}
    assert list(tmp_path.glob("*.tmp")) == []


def test_concurrent_puts_leave_valid_json_with_all_keys(tmp_path: Path) -> None:
    path = tmp_path / "s.json"
    store = ResponseStore(path)
    errors: list[BaseException] = []

    def work(i: int) -> None:
        try:
            for j in range(10):
                store.put(f"k{i}-{j}", "v" * 2000)
        except BaseException as exc:
            errors.append(exc)

    threads = [threading.Thread(target=work, args=(i,)) for i in range(16)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert errors == []
    data = json.loads(path.read_text(encoding="utf-8"))
    assert len(data) == 160
    assert list(tmp_path.glob("*.tmp")) == []
