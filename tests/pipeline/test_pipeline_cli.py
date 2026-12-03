"""Pipeline orchestration: steps run in order and the first failure stops the run."""

from collections.abc import Callable

import pytest

from lumen.pipeline.__main__ import STEPS, run


def _step(calls: list[str], name: str, code: int) -> tuple[str, Callable[[], int]]:
    def step() -> int:
        calls.append(name)
        return code

    return name, step


def test_runs_all_steps_in_order() -> None:
    calls: list[str] = []

    assert run([_step(calls, "a", 0), _step(calls, "b", 0)]) == 0
    assert calls == ["a", "b"]


def test_stops_at_first_failure(capsys: pytest.CaptureFixture[str]) -> None:
    calls: list[str] = []

    code = run([_step(calls, "a", 1), _step(calls, "b", 0)])

    assert code == 1 and calls == ["a"]
    assert "falhou em: a" in capsys.readouterr().out


def test_exception_in_step_stops_with_message(capsys: pytest.CaptureFixture[str]) -> None:
    def boom() -> int:
        raise ValueError("sem token")

    calls: list[str] = []

    assert run([("a", boom), _step(calls, "b", 0)]) == 1
    assert calls == []
    out = capsys.readouterr().out
    assert "sem token" in out and "falhou em: a" in out


def test_default_steps_cover_ingestion_dbt_and_quality() -> None:
    assert [name for name, _ in STEPS] == ["ingestão", "dbt build", "qualidade"]
