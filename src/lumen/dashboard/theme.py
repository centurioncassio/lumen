"""Visual theme: dark (default) and light palettes, page CSS and the Altair chart config.

Series colors come from a CVD-validated reference palette (blue slot), stepped per mode.
"""

from dataclasses import dataclass
from typing import Any, Final


@dataclass(frozen=True)
class Theme:
    name: str
    background: str
    glow_a: str
    glow_b: str
    surface: str
    surface_border: str
    sidebar: str
    text: str
    text_muted: str
    grid: str
    accent: str
    series: str
    series_soft: str
    shadow: str
    status_good: str
    status_warn: str
    status_bad: str


# Status colors are fixed across themes; each pill also carries its text label.
STATUS_GOOD: Final = "#0aac23"
STATUS_WARN: Final = "#fbb315"
STATUS_BAD: Final = "#dc3c3d"

DARK: Final = Theme(
    name="dark",
    background="#07090e",
    glow_a="rgba(51, 140, 237, 0.16)",
    glow_b="rgba(152, 135, 239, 0.12)",
    surface="rgba(255, 255, 255, 0.035)",
    surface_border="rgba(255, 255, 255, 0.08)",
    sidebar="rgba(10, 13, 20, 0.92)",
    text="#eef1f6",
    text_muted="#8b93a3",
    grid="rgba(255, 255, 255, 0.06)",
    accent="#5fb4ff",
    series="#338ced",
    series_soft="rgba(51, 140, 237, 0.18)",
    shadow="0 0 0 1px rgba(255,255,255,0.02), 0 12px 40px rgba(0, 0, 0, 0.45)",
    status_good=STATUS_GOOD,
    status_warn=STATUS_WARN,
    status_bad=STATUS_BAD,
)

LIGHT: Final = Theme(
    name="light",
    background="#f4f6fa",
    glow_a="rgba(37, 125, 224, 0.10)",
    glow_b="rgba(106, 76, 226, 0.07)",
    surface="rgba(255, 255, 255, 0.82)",
    surface_border="rgba(15, 23, 42, 0.08)",
    sidebar="rgba(255, 255, 255, 0.9)",
    text="#121722",
    text_muted="#5f6878",
    grid="rgba(15, 23, 42, 0.07)",
    accent="#1b64be",
    series="#257de0",
    series_soft="rgba(37, 125, 224, 0.14)",
    shadow="0 1px 2px rgba(15,23,42,0.04), 0 10px 30px rgba(15, 23, 42, 0.06)",
    status_good=STATUS_GOOD,
    status_warn=STATUS_WARN,
    status_bad=STATUS_BAD,
)

FONT_URL: Final = (
    "https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600"
    "&family=Space+Grotesk:wght@500;600;700&display=swap"
)
BODY_FONT: Final = "Inter, 'Segoe UI Variable', 'Segoe UI', system-ui, sans-serif"
DISPLAY_FONT: Final = "'Space Grotesk', Inter, 'Segoe UI', system-ui, sans-serif"


def page_css(theme: Theme) -> str:
    """CSS for the whole app. Pages fit the viewport: no page scroll on desktop sizes."""
    t = theme
    return f"""
<style>
@import url('{FONT_URL}');
:root {{
  --bg: {t.background}; --surface: {t.surface}; --border: {t.surface_border};
  --text: {t.text}; --muted: {t.text_muted}; --accent: {t.accent}; --shadow: {t.shadow};
  --series: {t.series};
}}
html, body, .stApp {{ color-scheme: {t.name}; }}
.stApp {{
  background:
    radial-gradient(1200px 600px at 8% -10%, {t.glow_a}, transparent 60%),
    radial-gradient(900px 500px at 105% 110%, {t.glow_b}, transparent 60%),
    var(--bg) !important;
  color: var(--text); font-family: {BODY_FONT};
}}
[data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stDecoration"],
[data-testid="stStatusWidget"] {{ display: none !important; }}
[data-testid="stMain"] {{ overflow: hidden; }}
[data-testid="stMainBlockContainer"] {{
  max-width: 100% !important; height: 100vh; padding: 1.6rem 2.2rem 1.4rem !important;
}}
[data-testid="stMainBlockContainer"] > div {{ height: 100%; }}
[data-testid="stSidebar"] {{
  background: {t.sidebar} !important; border-right: 1px solid var(--border);
  backdrop-filter: blur(18px);
}}
[data-testid="stSidebar"] * {{ color: var(--text); }}
[data-testid="stSidebarNavLink"] {{ border-radius: 10px; }}
[data-testid="stSidebarNavLink"] span {{ color: var(--muted) !important; font-weight: 500; }}
[data-testid="stSidebarNavLink"][aria-current="page"] {{
  background: {t.series_soft} !important;
}}
[data-testid="stSidebarNavLink"][aria-current="page"] span {{ color: var(--text) !important; }}
[data-testid="stSidebar"] [data-testid="stDateInput"] * {{
  background-color: transparent !important; color: var(--text) !important;
  -webkit-text-fill-color: var(--text);
}}
[data-testid="stSidebar"] [data-testid="stDateInput"] > div:has(input) {{
  background: var(--surface) !important; border: 1px solid var(--border) !important;
  border-radius: 10px;
}}
[data-testid="stWidgetLabel"] p {{
  color: var(--muted) !important; font-size: 0.72rem !important; letter-spacing: 0.08em;
  text-transform: uppercase;
}}
h1, h2, h3 {{
  font-family: {DISPLAY_FONT}; color: var(--text) !important; letter-spacing: -0.02em;
}}

.lm-header {{
  display: flex; justify-content: space-between; align-items: flex-end; margin-bottom: 0.2rem;
}}
.lm-eyebrow {{
  color: var(--accent); font-size: 0.7rem; letter-spacing: 0.22em; text-transform: uppercase;
  font-weight: 600;
}}
.lm-title {{
  font-family: {DISPLAY_FONT}; font-weight: 600; color: var(--text);
  font-size: clamp(1.3rem, 2.1vw, 2rem); letter-spacing: -0.03em; line-height: 1.15;
}}
.lm-note {{ color: var(--muted); font-size: 0.74rem; max-width: 46ch; text-align: right; }}

.lm-kpis {{ display: grid; grid-template-columns: repeat(var(--cols, 5), 1fr); gap: 0.9rem; }}
.lm-card {{
  background: var(--surface); border: 1px solid var(--border); border-radius: 16px;
  box-shadow: var(--shadow); backdrop-filter: blur(14px);
}}
.lm-kpi {{
  padding: clamp(0.6rem, 1.4vh, 1rem) 1.1rem; position: relative; overflow: hidden;
  container-type: inline-size;
}}
.lm-kpi::before {{
  content: ""; position: absolute; inset: 0 auto auto 0; height: 2px; width: 100%;
  background: linear-gradient(90deg, {t.series}, transparent 70%); opacity: 0.85;
}}
.lm-kpi-label {{
  color: var(--muted); font-size: 0.68rem; letter-spacing: 0.12em; text-transform: uppercase;
}}
.lm-kpi-value {{
  font-family: {DISPLAY_FONT}; font-weight: 600; color: var(--text);
  font-size: clamp(1rem, 10.5cqi, 1.9rem); letter-spacing: -0.02em; margin-top: 0.25rem;
  white-space: nowrap;
}}
.lm-kpi-hint {{ color: var(--muted); font-size: 0.7rem; margin-top: 0.1rem; }}

.lm-chart-title {{
  font-family: {DISPLAY_FONT}; font-weight: 600; font-size: 0.95rem; color: var(--text);
}}
.lm-chart-sub {{ color: var(--muted); font-size: 0.72rem; }}

[class*="st-key-panel"] {{
  background: var(--surface); border: 1px solid var(--border) !important; border-radius: 16px;
  box-shadow: var(--shadow); padding: 0.9rem 1rem 0.4rem; backdrop-filter: blur(14px);
}}
[class*="st-key-panel-half"] {{
  height: calc((100vh - var(--chrome, 268px)) / 2) !important;
  min-height: 0; flex: 0 0 auto !important;
  box-sizing: border-box;
}}
[class*="st-key-panel-full"] {{
  height: calc(100vh - var(--chrome, 268px) + 1rem) !important;
  min-height: 0; flex: 0 0 auto !important;
  box-sizing: border-box;
}}
[class*="st-key-panel-"] > * {{ min-height: 0; }}
[data-testid="stVegaLiteChart"] {{ background: transparent !important; }}

.lm-table {{ width: 100%; border-collapse: collapse; font-size: 0.8rem; white-space: nowrap; }}
.lm-table th {{
  text-align: left; color: var(--muted); font-weight: 500; font-size: 0.66rem;
  letter-spacing: 0.1em; text-transform: uppercase; padding: 0.45rem 0.5rem;
  border-bottom: 1px solid var(--border);
}}
.lm-table td {{
  padding: 0.55rem 0.5rem; border-bottom: 1px solid var(--border); color: var(--text);
}}
.lm-table td.num {{ text-align: right; font-variant-numeric: tabular-nums; }}
.lm-table th.num {{ text-align: right; }}
.lm-table-compact {{ font-size: 0.78rem; }}
.lm-table-compact td {{ padding: clamp(0.15rem, 0.75vh, 0.55rem) 0.5rem; line-height: 1.25; }}
.lm-table code {{ font-size: 0.75rem; }}
.lm-pill {{
  display: inline-block; padding: 0.02rem 0.5rem; border-radius: 999px; font-size: 0.66rem;
  font-weight: 600; letter-spacing: 0.04em; border: 1px solid currentColor;
}}
.lm-pill-pass {{ color: {t.status_good}; }}
.lm-pill-warn {{ color: {t.status_warn}; }}
.lm-pill-fail {{ color: {t.status_bad}; }}
.lm-bar {{ height: 4px; border-radius: 2px; background: var(--series); opacity: 0.85; }}

[data-testid="stChatInput"] {{ background: transparent !important; }}
[data-testid="stChatInput"] textarea {{ color: var(--text) !important; }}
[data-testid="stChatInput"] > div {{
  background: var(--surface) !important; border: 1px solid var(--border) !important;
  border-radius: 14px !important;
}}
[data-testid="stBottomBlockContainer"] {{ background: transparent !important; }}
[data-testid="stBottom"] > div {{ background: transparent !important; }}
.stMarkdown p, [data-testid="stCaptionContainer"] {{ color: var(--muted); }}
[data-testid="stAlert"] > div {{
  background: var(--surface) !important; border: 1px solid var(--border); border-radius: 14px;
  border-left: 3px solid var(--accent);
}}
[data-testid="stAlert"] p {{ color: var(--text) !important; }}
.lm-insights {{ margin-top: 1.1rem; display: grid; gap: 0.6rem; }}
.lm-insight {{
  border-left: 2px solid var(--series); padding: 0.15rem 0 0.15rem 0.8rem;
  color: var(--text); font-size: 0.82rem; line-height: 1.45;
}}
.lm-insight b {{ font-family: {DISPLAY_FONT}; font-weight: 600; }}
.lm-empty {{ padding: clamp(1.2rem, 4vh, 2.4rem) 1.6rem; margin-top: 1rem; }}
.lm-empty-title {{
  font-family: {DISPLAY_FONT}; font-weight: 600; font-size: 1.1rem; color: var(--text);
}}
.lm-empty-text {{ color: var(--muted); font-size: 0.85rem; margin-top: 0.35rem; max-width: 70ch; }}
.lm-chips {{ display: flex; flex-wrap: wrap; gap: 0.5rem; margin-top: 1.1rem; }}
.lm-chip {{
  border: 1px solid var(--border); border-radius: 999px; padding: 0.4rem 0.85rem;
  font-size: 0.8rem; color: var(--muted); background: var(--surface);
}}
.lm-pulse {{
  display: inline-block; width: 8px; height: 8px; border-radius: 50%;
  background: var(--accent); margin-right: 0.5rem; box-shadow: 0 0 0 0 var(--accent);
  animation: lm-pulse 2.2s infinite;
}}
@keyframes lm-pulse {{
  0% {{ box-shadow: 0 0 0 0 {t.glow_a}; }} 70% {{ box-shadow: 0 0 0 10px transparent; }}
  100% {{ box-shadow: 0 0 0 0 transparent; }}
}}
[data-testid="stCode"] pre {{
  background: var(--surface) !important; border: 1px solid var(--border); border-radius: 12px;
}}

@media (max-width: 900px) {{
  [data-testid="stMain"] {{ overflow: auto; }}
  [data-testid="stMainBlockContainer"] {{ height: auto; }}
  .lm-kpis {{ grid-template-columns: repeat(2, 1fr); }}
}}
</style>
"""


def altair_config(theme: Theme) -> dict[str, Any]:
    """Vega-Lite config: transparent background, recessive axes and grid, theme fonts."""
    t = theme
    return {
        "background": "transparent",
        "view": {"stroke": None},
        "font": BODY_FONT,
        "axis": {
            "labelColor": t.text_muted,
            "titleColor": t.text_muted,
            "gridColor": t.grid,
            "domain": False,
            "tickColor": t.grid,
            "labelFontSize": 11,
            "titleFontSize": 11,
            "titleFontWeight": 500,
            "labelPadding": 6,
        },
        "axisX": {"grid": False},
        "axisY": {"tickCount": 4, "ticks": False},
    }
