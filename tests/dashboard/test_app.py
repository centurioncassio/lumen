"""The Streamlit pages render on the sample without errors."""

import re
import subprocess
import sys
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest
from streamlit.testing.v1.element_tree import Html

from lumen.dashboard.app import dashboard_cards
from lumen.dashboard.charts import brl, brl_compact, integer
from lumen.dashboard.theme import DARK, LIGHT, MIN_FONT_PX, altair_config, page_css
from lumen.kpis.overview import Summary, summary
from lumen.kpis.period import Period
from lumen.quality.report import CHECKS
from lumen.settings import open_readonly

ENTRY_POINT = Path(__file__).parents[2] / "streamlit_app.py"


@pytest.fixture
def app_env(sample_marts_db: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setenv("LUMEN_DUCKDB_PATH", str(sample_marts_db))
    return sample_marts_db


def _html(app: AppTest) -> str:
    return "".join(str(element.value) for element in app.get("html") if isinstance(element, Html))


def test_dashboard_renders_kpis_in_pt_br(app_env: Path) -> None:
    with open_readonly(app_env) as connection:
        kpis = summary(connection)
    cards = dashboard_cards(kpis)

    app = AppTest.from_file(str(ENTRY_POINT)).run(timeout=30)

    assert not app.exception
    html = _html(app)
    for label, value, _ in cards:
        assert label in html and value in html
    assert [label for label, _, _ in cards] == [
        "Receita",
        "Pedidos",
        "Ticket médio",
        "Entregas atrasadas",
        "Nota média",
    ]


def test_dashboard_cards_format_numbers_in_pt_br() -> None:
    kpis = Summary(
        revenue=Decimal("15735527.03"),
        orders=98207,
        average_ticket=Decimal("160.23"),
        delivered=96476,
        late=6535,
        late_rate=0.0677,
        reviewed=98673,
        average_review=4.0864,
    )

    values = [value for _, value, _ in dashboard_cards(kpis)]

    assert values == ["R$ 15.735.527,03", "98.207", "R$ 160,23", "6,8%", "4,09"]


def test_period_filter_narrows_the_kpis(app_env: Path) -> None:
    with open_readonly(app_env) as connection:
        kpis_2017 = summary(connection, Period(date(2017, 1, 1), date(2017, 12, 31)))

    app = AppTest.from_file(str(ENTRY_POINT)).run(timeout=30)
    app.sidebar.date_input[0].set_value((date(2017, 1, 1), date(2017, 12, 31))).run(timeout=30)

    assert not app.exception
    html = _html(app)
    assert brl(kpis_2017.revenue) in html
    assert integer(kpis_2017.orders) in html


def test_light_theme_toggle_switches_palette(app_env: Path) -> None:
    app = AppTest.from_file(str(ENTRY_POINT)).run(timeout=30)
    assert DARK.background in _html(app)

    app.sidebar.toggle[0].set_value(True).run(timeout=30)

    assert not app.exception
    assert LIGHT.background in _html(app) and DARK.background not in _html(app)


@pytest.mark.usefixtures("app_env")
def test_delay_review_page_shows_comparison() -> None:
    def page_only() -> None:
        from lumen.dashboard.app import delay_review_page

        delay_review_page()

    app = AppTest.from_function(page_only).run(timeout=30)

    assert not app.exception
    html = _html(app)
    assert all(label in html for label in ("Nota no prazo", "Nota com atraso", "Diferença"))
    assert "IC 95%" in html


@pytest.mark.usefixtures("app_env")
def test_quality_page_lists_every_check() -> None:
    def page_only() -> None:
        from lumen.dashboard.app import quality_page

        quality_page()

    app = AppTest.from_function(page_only).run(timeout=30)

    assert not app.exception
    html = _html(app)
    assert all(check.name in html for check in CHECKS)


@pytest.mark.usefixtures("app_env")
def test_chat_page_without_llm_config_shows_clear_error(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_MODEL", raising=False)

    def chat_only() -> None:
        from lumen.dashboard.app import chat_page

        chat_page()

    app = AppTest.from_function(chat_only).run(timeout=30)

    assert not app.exception
    assert any("GEMINI_API_KEY" in error.value for error in app.error)


def test_typography_enforces_minimum_readable_font_size() -> None:
    """Every CSS font-size (rem/px) and Altair axis label must be at least MIN_FONT_PX."""
    rem_pattern = re.compile(r"font-size\s*:\s*([0-9.]+)rem")
    px_pattern = re.compile(r"font-size\s*:\s*([0-9.]+)px")
    for theme in (DARK, LIGHT):
        css = page_css(theme)
        for match in rem_pattern.findall(css):
            assert float(match) * 16.0 >= MIN_FONT_PX, f"{match}rem below {MIN_FONT_PX}px"
        for match in px_pattern.findall(css):
            assert float(match) >= MIN_FONT_PX, f"{match}px below {MIN_FONT_PX}px"
        axis = altair_config(theme)["axis"]
        assert axis["labelFontSize"] >= MIN_FONT_PX
        assert axis["titleFontSize"] >= MIN_FONT_PX


def test_brl_compact_formats_pt_br_scales() -> None:
    assert brl_compact(Decimal("1250000")) == "R$ 1,2 mi"
    assert brl_compact(452300.0) == "R$ 452 mil"
    assert brl_compact(890.0) == "R$ 890"


def test_delay_review_page_renders_inline_dissatisfaction_meter(app_env: Path) -> None:
    def page_only() -> None:
        from lumen.dashboard.app import delay_review_page

        delay_review_page()

    app = AppTest.from_function(page_only).run(timeout=30)

    assert not app.exception
    html = _html(app)
    assert "lm-share-fill" in html
    assert "Queda:" in html


def test_dashboard_app_imports_chat_and_llm_lazily() -> None:
    check = (
        "import sys, lumen.dashboard.app; "
        "assert 'lumen.llm.factory' not in sys.modules; "
        "assert 'lumen.chat.service' not in sys.modules"
    )
    completed = subprocess.run([sys.executable, "-c", check], check=False, capture_output=True)
    assert completed.returncode == 0, completed.stderr.decode()


def test_page_css_imports_theme_fonts_inside_style_block() -> None:
    for theme in (DARK, LIGHT):
        css = page_css(theme)
        assert "<link" not in css
        assert "@import url(" in css
        assert "fonts.googleapis.com" in css


def test_app_icon_asset_ships_with_the_package() -> None:
    from lumen.dashboard.app import APP_ICON

    assert APP_ICON.is_file()
    assert APP_ICON.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"


def test_assistant_avatar_is_the_app_icon() -> None:
    from lumen.dashboard.app import APP_ICON, ASSISTANT_AVATAR

    assert str(APP_ICON) == ASSISTANT_AVATAR
