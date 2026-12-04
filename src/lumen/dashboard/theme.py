"""Visual theme: futuristic dark (default) and light palettes, CSS and Altair config.

Prioritizes maximum data readability: high-contrast typography, a 13px minimum font floor
across UI and charts, and semantic status/accent cues.
"""

from dataclasses import dataclass
from typing import Any, Final

MIN_FONT_PX: Final = 13


@dataclass(frozen=True)
class Theme:
    name: str
    background: str
    glow_a: str
    glow_b: str
    grid_bg: str
    surface: str
    surface_elevated: str
    surface_border: str
    surface_border_strong: str
    sidebar: str
    text: str
    text_secondary: str
    text_muted: str
    grid: str
    accent: str
    accent_secondary: str
    series: str
    series_highlight: str
    series_soft: str
    shadow: str
    status_good: str
    status_good_bg: str
    status_warn: str
    status_warn_bg: str
    status_bad: str
    status_bad_bg: str


DARK: Final = Theme(
    name="dark",
    background="#050811",
    glow_a="rgba(56, 189, 248, 0.16)",
    glow_b="rgba(129, 140, 248, 0.14)",
    grid_bg="rgba(148, 163, 184, 0.035)",
    surface="rgba(13, 20, 36, 0.80)",
    surface_elevated="rgba(20, 31, 54, 0.90)",
    surface_border="rgba(148, 163, 184, 0.16)",
    surface_border_strong="rgba(56, 189, 248, 0.38)",
    sidebar="rgba(8, 12, 24, 0.95)",
    text="#f1f5f9",
    text_secondary="#cbd5e1",
    text_muted="#9fb0c9",
    grid="rgba(148, 163, 184, 0.12)",
    accent="#38bdf8",
    accent_secondary="#818cf8",
    series="#38bdf8",
    series_highlight="#7dd3fc",
    series_soft="rgba(56, 189, 248, 0.20)",
    shadow="0 1px 0 0 rgba(255, 255, 255, 0.05) inset, 0 14px 36px rgba(0, 0, 0, 0.50)",
    status_good="#22c55e",
    status_good_bg="rgba(34, 197, 94, 0.14)",
    status_warn="#f59e0b",
    status_warn_bg="rgba(245, 158, 11, 0.14)",
    status_bad="#f43f5e",
    status_bad_bg="rgba(244, 63, 94, 0.15)",
)

LIGHT: Final = Theme(
    name="light",
    background="#eef3f9",
    glow_a="rgba(14, 165, 233, 0.12)",
    glow_b="rgba(99, 102, 241, 0.09)",
    grid_bg="rgba(15, 23, 42, 0.03)",
    surface="rgba(255, 255, 255, 0.88)",
    surface_elevated="rgba(255, 255, 255, 0.98)",
    surface_border="rgba(15, 23, 42, 0.10)",
    surface_border_strong="rgba(2, 132, 199, 0.42)",
    sidebar="rgba(248, 250, 253, 0.96)",
    text="#0f172a",
    text_secondary="#334155",
    text_muted="#475569",
    grid="rgba(15, 23, 42, 0.09)",
    accent="#0284c7",
    accent_secondary="#4f46e5",
    series="#0284c7",
    series_highlight="#0369a1",
    series_soft="rgba(2, 132, 199, 0.15)",
    shadow="0 1px 0 0 rgba(255, 255, 255, 0.85) inset, 0 10px 28px rgba(15, 23, 42, 0.08)",
    status_good="#15803d",
    status_good_bg="rgba(21, 128, 61, 0.12)",
    status_warn="#b45309",
    status_warn_bg="rgba(180, 83, 9, 0.12)",
    status_bad="#be123c",
    status_bad_bg="rgba(190, 18, 60, 0.12)",
)

FONT_URL: Final = (
    "https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700"
    "&family=JetBrains+Mono:wght@500;600"
    "&family=Space+Grotesk:wght@500;600;700"
    "&family=Orbitron:wght@600;800&display=swap"
)
BRAND_FONT: Final = "Orbitron, 'Space Grotesk', 'Segoe UI', system-ui, sans-serif"
BODY_FONT: Final = "Inter, 'Segoe UI Variable', 'Segoe UI', system-ui, sans-serif"
DISPLAY_FONT: Final = "'Space Grotesk', Inter, 'Segoe UI', system-ui, sans-serif"
MONO_FONT: Final = "'JetBrains Mono', 'Cascadia Code', ui-monospace, monospace"


def page_css(theme: Theme) -> str:
    """CSS for the whole app: futuristic telemetry aesthetic with >= 13px legible typography."""
    t = theme
    return f"""
<style>
@import url('{FONT_URL}');
:root {{
  --bg: {t.background};
  --surface: {t.surface};
  --surface-elevated: {t.surface_elevated};
  --border: {t.surface_border};
  --border-strong: {t.surface_border_strong};
  --text: {t.text};
  --text-secondary: {t.text_secondary};
  --muted: {t.text_muted};
  --accent: {t.accent};
  --accent-2: {t.accent_secondary};
  --series: {t.series};
  --series-soft: {t.series_soft};
  --shadow: {t.shadow};
  --good: {t.status_good};
  --good-bg: {t.status_good_bg};
  --warn: {t.status_warn};
  --warn-bg: {t.status_warn_bg};
  --bad: {t.status_bad};
  --bad-bg: {t.status_bad_bg};
}}
html, body, .stApp {{
  color-scheme: {t.name};
  font-size: 16px;
}}
.stApp {{
  background:
    radial-gradient(1100px 560px at 6% -8%, {t.glow_a}, transparent 60%),
    radial-gradient(920px 520px at 104% 108%, {t.glow_b}, transparent 60%),
    linear-gradient(to right, {t.grid_bg} 1px, transparent 1px),
    linear-gradient(to bottom, {t.grid_bg} 1px, transparent 1px),
    var(--bg) !important;
  background-size: 100% 100%, 100% 100%, 44px 44px, 44px 44px, 100% 100% !important;
  color: var(--text);
  font-family: {BODY_FONT};
}}
/* Header and toolbar stay: they hold the button that reopens a collapsed sidebar. */
/* It spans the top of the page: let clicks pass through, except on the reopen button. */
[data-testid="stHeader"] {{ background: transparent !important; pointer-events: none !important; }}
[data-testid="stToolbarActions"], [data-testid="stMainMenu"], [data-testid="stAppDeployButton"],
[data-testid="stDecoration"], [data-testid="stStatusWidget"] {{ display: none !important; }}
[data-testid="stExpandSidebarButton"] {{
  color: var(--text) !important;
  background: var(--surface) !important;
  border: 1px solid var(--border-strong) !important;
  border-radius: 10px !important;
  pointer-events: auto !important;
}}

[data-testid="stMain"] {{
  overflow-y: auto;
  scrollbar-width: thin;
  scrollbar-color: var(--border-strong) transparent;
}}
[data-testid="stMainBlockContainer"] {{
  max-width: 100% !important;
  /* Flex child of the scroll area: fills the space left by the sticky question box and
     grows with long chats instead of shrinking under it. */
  flex: 1 0 auto !important;
  padding: 1.35rem 2.1rem 1.4rem !important;
}}

/* Sidebar */
[data-testid="stSidebar"] {{
  background: {t.sidebar} !important;
  border-right: 1px solid var(--border);
  backdrop-filter: blur(20px);
}}
[data-testid="stSidebar"] * {{ color: var(--text); }}
.lm-brand {{
  padding: 0 0.25rem 1.1rem;
  margin-bottom: 0.6rem;
  border-bottom: 1px solid var(--border);
}}
.lm-brand-name {{
  display: flex;
  align-items: center;
  gap: 0.7rem;
  font-family: {BRAND_FONT};
  font-size: 1.95rem;
  font-weight: 800;
  letter-spacing: 0.14em;
  line-height: 1;
}}
.lm-brand-word {{
  background: linear-gradient(90deg, var(--text) 0%, var(--accent) 120%);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent !important;
  filter: drop-shadow(0 0 10px color-mix(in srgb, var(--accent) 35%, transparent));
}}
/* Mark: a glowing regular heptagon ring with a light core ("lumen" is a unit of light).
   Vertices at angle -90 + k*360/7 on the circle inscribed in a square box. */
.lm-mark {{
  --size: 34px;
  --hole: {t.sidebar};
  position: relative;
  width: var(--size);
  height: var(--size);
  flex: none;
  filter: drop-shadow(0 0 calc(var(--size) / 4) var(--accent));
}}
.lm-mark::before, .lm-mark::after {{
  content: "";
  position: absolute;
  clip-path: polygon(50% 0%, 89.09% 18.83%, 98.75% 61.13%, 71.69% 95.05%,
                     28.31% 95.05%, 1.25% 61.13%, 10.91% 18.83%);
}}
.lm-mark::before {{
  inset: 0;
  background: linear-gradient(135deg, var(--accent), var(--accent-2));
}}
.lm-mark::after {{
  inset: calc(var(--size) * 0.1);
  background: var(--hole);
}}
.lm-mark-core {{
  position: absolute;
  z-index: 1;
  inset: 34%;
  border-radius: 50%;
  background: linear-gradient(135deg, var(--accent), var(--accent-2));
  box-shadow: 0 0 calc(var(--size) / 3) var(--accent);
}}
.lm-brand-sub {{
  display: flex;
  flex-direction: column;
  gap: 0.2rem;
  margin-top: 0.7rem;
  font-family: {BRAND_FONT};
  font-size: 0.82rem;
  font-weight: 600;
  letter-spacing: 0.18em;
  text-transform: uppercase;
  color: var(--muted) !important;
}}
.lm-brand-company {{ color: var(--text) !important; }}
[data-testid="stSidebarNavLink"] {{
  border-radius: 12px;
  padding: 0.45rem 0.75rem !important;
  margin-bottom: 0.2rem;
  border: 1px solid transparent;
  transition: background 0.18s ease, border-color 0.18s ease;
}}
[data-testid="stSidebarNavLink"]:hover {{
  background: var(--surface) !important;
  border-color: var(--border);
}}
[data-testid="stSidebarNavLink"] span {{
  color: var(--text-secondary) !important;
  font-weight: 500;
  font-size: 0.95rem !important;
}}
[data-testid="stSidebarNavLink"][aria-current="page"] {{
  background: var(--series-soft) !important;
  border-color: var(--border-strong);
  box-shadow: 0 0 18px rgba(56, 189, 248, 0.10);
}}
[data-testid="stSidebarNavLink"][aria-current="page"] span {{
  color: var(--text) !important;
  font-weight: 600;
}}
[data-testid="stSidebar"] [data-testid="stDateInput"] * {{
  background-color: transparent !important;
  color: var(--text) !important;
  -webkit-text-fill-color: var(--text);
  font-size: 0.92rem !important;
}}
[data-testid="stSidebar"] [data-testid="stDateInput"] > div:has(input) {{
  background: var(--surface) !important;
  border: 1px solid var(--border) !important;
  border-radius: 12px;
}}
[data-testid="stWidgetLabel"] p {{
  color: var(--text-secondary) !important;
  font-size: 0.875rem !important;
  font-weight: 600 !important;
  letter-spacing: 0.02em;
}}
[data-testid="stCheckbox"] label span,
[data-testid="stToggle"] label span {{
  font-size: 0.92rem !important;
  color: var(--text) !important;
}}

h1, h2, h3 {{
  font-family: {DISPLAY_FONT};
  color: var(--text) !important;
  letter-spacing: -0.02em;
}}

/* Page header */
.lm-header {{
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  gap: 1.5rem;
  margin-bottom: 0.35rem;
  flex-wrap: wrap;
}}
.lm-eyebrow {{
  display: inline-flex;
  align-items: center;
  gap: 0.45rem;
  color: var(--accent);
  font-size: 0.8125rem;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  font-weight: 700;
}}
.lm-title {{
  font-family: {DISPLAY_FONT};
  font-weight: 700;
  color: var(--text);
  font-size: clamp(1.55rem, 2.2vw, 2.15rem);
  letter-spacing: -0.03em;
  line-height: 1.15;
  margin-top: 0.15rem;
}}
.lm-header-right {{
  flex: 1 1 320px;
  min-width: 0;
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 0.35rem;
}}
.lm-period-badge {{
  display: inline-flex;
  align-items: center;
  gap: 0.45rem;
  padding: 0.3rem 0.8rem;
  border-radius: 999px;
  background: var(--surface);
  border: 1px solid var(--border-strong);
  color: var(--text);
  font-size: 0.85rem;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
}}
.lm-period-dot {{
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--accent);
  box-shadow: 0 0 8px var(--accent);
}}
.lm-note {{
  color: var(--text-secondary);
  font-size: 0.875rem;
  max-width: 54ch;
  text-align: right;
  line-height: 1.4;
}}

/* KPI strip */
.lm-kpis {{
  display: grid;
  grid-template-columns: repeat(var(--cols, 5), minmax(0, 1fr));
  gap: 0.95rem;
}}
.lm-card {{
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 16px;
  box-shadow: var(--shadow);
  backdrop-filter: blur(16px);
  transition: border-color 0.2s ease, transform 0.2s ease, background 0.2s ease;
}}
.lm-kpi {{
  padding: 0.95rem 1.15rem;
  position: relative;
  overflow: hidden;
  container-type: inline-size;
  --kpi-accent: var(--accent);
}}
.lm-kpi:hover {{
  border-color: var(--border-strong);
  background: var(--surface-elevated);
  transform: translateY(-1px);
}}
.lm-kpi::before {{
  content: "";
  position: absolute;
  inset: 0 auto auto 0;
  height: 3px;
  width: 100%;
  background: linear-gradient(90deg, var(--kpi-accent), transparent 82%);
  opacity: 0.95;
}}
.lm-kpi-good {{ --kpi-accent: var(--good); }}
.lm-kpi-warn {{ --kpi-accent: var(--warn); }}
.lm-kpi-bad {{ --kpi-accent: var(--bad); }}
.lm-kpi-secondary {{ --kpi-accent: var(--accent-2); }}

.lm-kpi-label {{
  color: var(--text-secondary);
  font-size: 0.875rem;
  font-weight: 600;
  letter-spacing: 0.01em;
}}
.lm-kpi-value {{
  font-family: {DISPLAY_FONT};
  font-weight: 700;
  color: var(--text);
  font-size: clamp(1.05rem, 10.2cqi, 2.1rem);
  font-variant-numeric: tabular-nums;
  letter-spacing: -0.025em;
  line-height: 1.18;
  margin-top: 0.3rem;
  white-space: nowrap;
}}
.lm-kpi-good .lm-kpi-value {{ color: var(--good); }}
.lm-kpi-bad .lm-kpi-value {{ color: var(--bad); }}
.lm-kpi-hint {{
  color: var(--muted);
  font-size: 0.825rem;
  line-height: 1.35;
  margin-top: 0.2rem;
}}

/* Chart and table panels */
.lm-panel-head {{
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: 0.75rem;
  margin-bottom: 0.3rem;
}}
.lm-chart-title {{
  font-family: {DISPLAY_FONT};
  font-weight: 700;
  font-size: 1.08rem;
  color: var(--text);
  letter-spacing: -0.015em;
}}
.lm-chart-sub {{
  color: var(--muted);
  font-size: 0.86rem;
  line-height: 1.35;
  margin-bottom: 0.35rem;
}}
.lm-chart-stat {{
  font-family: {MONO_FONT};
  font-size: 0.825rem;
  font-weight: 600;
  color: var(--accent);
  white-space: nowrap;
}}

[class*="st-key-panel"] {{
  background: var(--surface);
  border: 1px solid var(--border) !important;
  border-radius: 18px;
  box-shadow: var(--shadow);
  padding: 1rem 1.2rem 0.65rem;
  backdrop-filter: blur(16px);
  transition: border-color 0.2s ease;
}}
[class*="st-key-panel"]:hover {{
  border-color: var(--border-strong) !important;
}}
[class*="st-key-panel-half"] {{
  height: min(calc((100vh - 300px) / 2), 430px) !important;
  min-height: 0;
  flex: 0 0 auto !important;
  box-sizing: border-box;
}}
[class*="st-key-panel-full"] {{
  height: min(calc(100vh - 250px), 720px) !important;
  min-height: 0;
  flex: 0 0 auto !important;
  overflow-y: auto;
  box-sizing: border-box;
}}
[class*="st-key-panel-chart-full"] {{
  height: min(calc(100vh - 250px), 720px) !important;
  min-height: 0;
  flex: 0 0 auto !important;
  box-sizing: border-box;
}}
[class*="st-key-panel-"] > * {{ min-height: 0; }}
[data-testid="stVegaLiteChart"] {{ background: transparent !important; }}

/* Tables */
.lm-table {{
  width: 100%;
  border-collapse: collapse;
  font-size: 0.92rem;
  margin-top: 0.35rem;
}}
.lm-table th {{
  text-align: left;
  color: var(--text-secondary);
  font-weight: 600;
  font-size: 0.825rem;
  letter-spacing: 0.04em;
  text-transform: uppercase;
  padding: 0.6rem 0.65rem;
  border-bottom: 1px solid var(--border-strong);
  white-space: nowrap;
}}
.lm-table td {{
  padding: 0.62rem 0.5rem;
  border-bottom: 1px solid var(--border);
  color: var(--text);
  line-height: 1.35;
}}
.lm-table tbody tr:hover {{
  background: var(--surface-elevated);
}}
.lm-table td:first-child {{ white-space: nowrap; }}
.lm-table td.num {{
  text-align: right;
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}}
.lm-table th.num {{ text-align: right; }}
.lm-table-compact {{ font-size: 0.88rem; }}
.lm-table-compact td {{ padding: clamp(0.12rem, 0.6vh, 0.5rem) 0.6rem; line-height: 1.2; }}
.lm-table-compact .lm-pill {{ padding: 0.1rem 0.6rem; }}
.lm-table code, .lm-chart-sub code {{
  font-family: {MONO_FONT};
  font-size: 0.84rem;
  padding: 0.1rem 0.35rem;
  border-radius: 6px;
  background: var(--surface-elevated);
  border: 1px solid var(--border);
  color: var(--accent);
}}

/* Inline bar inside table cells */
.lm-share-cell {{
  display: inline-flex;
  align-items: center;
  justify-content: flex-end;
  gap: 0.55rem;
  min-width: 112px;
}}
.lm-share-track {{
  display: block;
  width: clamp(28px, 3vw, 58px);
  height: 7px;
  border-radius: 999px;
  background: var(--border);
  overflow: hidden;
  flex-shrink: 0;
}}
.lm-share-fill {{
  display: block;
  height: 100%;
  border-radius: 999px;
}}

/* Status pills */
.lm-pill {{
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  padding: 0.18rem 0.68rem;
  border-radius: 999px;
  font-size: 0.8125rem;
  font-weight: 600;
  letter-spacing: 0.02em;
  border: 1px solid currentColor;
  white-space: nowrap;
}}
.lm-pill::before {{
  content: "";
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: currentColor;
}}
.lm-pill-pass {{ color: var(--good); background: var(--good-bg); }}
.lm-pill-warn {{ color: var(--warn); background: var(--warn-bg); }}
.lm-pill-fail {{ color: var(--bad); background: var(--bad-bg); }}

/* Insights */
.lm-insights {{
  margin-top: 1.15rem;
  display: grid;
  gap: 0.7rem;
}}
.lm-insight {{
  background: var(--surface-elevated);
  border: 1px solid var(--border);
  border-left: 3px solid var(--accent);
  border-radius: 12px;
  padding: 0.72rem 0.95rem;
  color: var(--text);
  font-size: 0.94rem;
  line-height: 1.5;
}}
.lm-insight b {{
  font-family: {DISPLAY_FONT};
  font-weight: 700;
  color: var(--accent);
}}

/* Chat */
[data-testid="stChatInput"] {{ background: transparent !important; }}
[data-testid="stChatInput"] textarea {{
  color: var(--text) !important;
  font-size: 1.1rem !important;
}}
/* Conversation text: larger and airier than the dashboard body, for reading (ADR-0014). */
[data-testid="stChatMessage"] .stMarkdown p,
[data-testid="stChatMessage"] .stMarkdown li {{
  color: var(--text) !important;
  font-size: 1.15rem !important;
  line-height: 1.7 !important;
}}
[data-testid="stChatMessage"] .stMarkdown li {{ margin-bottom: 0.35rem; }}
[data-testid="stChatInput"] > div {{
  background: var(--surface) !important;
  border: 1px solid var(--border-strong) !important;
  border-radius: 16px !important;
  box-shadow: var(--shadow);
}}
[data-testid="stBottomBlockContainer"] {{ background: transparent !important; }}
/* The sticky question box is opaque, so messages scrolling past it never show through. */
[data-testid="stBottom"] > div {{ background: var(--bg) !important; }}
/* Streamlit reuses the welcome block for the first turn: hide its leftovers while it runs. */
.st-key-lm-chat [data-stale="true"] {{ display: none !important; }}
.st-key-lm-scroll {{ display: none !important; }}
/* Chat page: centered reading column, like a commercial assistant. */
.st-key-lm-chat, .st-key-lm-chat-new, .st-key-lm-welcome {{
  max-width: 820px;
  margin-left: auto;
  margin-right: auto;
}}
[data-testid="stBottomBlockContainer"] {{ max-width: 868px; }}
/* Empty state: greeting, question box and suggestions centered on the screen. */
.st-key-lm-welcome {{
  min-height: calc(100vh - 9rem);
  justify-content: center;
  gap: 1.1rem;
}}
.lm-hero {{ text-align: center; }}
.lm-hero-mark {{
  --size: 52px;
  --hole: var(--bg);
  margin: 0 auto 1rem;
  animation: lm-breathe 3.2s ease-in-out infinite;
}}
@keyframes lm-breathe {{
  0%, 100% {{ transform: scale(1); opacity: 0.85; }}
  50% {{ transform: scale(1.1); opacity: 1; }}
}}
.lm-hero-title {{
  font-family: {DISPLAY_FONT};
  font-size: 1.9rem;
  font-weight: 600;
  color: var(--text);
}}
.lm-hero-sub {{
  margin-top: 0.5rem;
  font-size: 0.95rem;
  color: var(--muted);
}}
.st-key-lm-welcome [data-testid="stChatInput"] > div {{ border-radius: 28px !important; }}
.st-key-lm-suggestions {{ gap: 0.15rem; padding-left: 0.6rem; }}
.st-key-lm-suggestions button {{
  justify-content: flex-start !important;
  padding: 0.45rem 0.6rem !important;
  border-radius: 12px !important;
}}
.st-key-lm-suggestions button:hover {{ background: var(--surface) !important; }}
.st-key-lm-suggestions button p {{
  font-size: 1rem !important;
  color: var(--text-secondary) !important;
}}
.st-key-lm-suggestions button:hover p {{ color: var(--text) !important; }}
.st-key-lm-suggestions button [data-testid="stIconMaterial"] {{ color: var(--accent); }}
/* User turns: right-aligned bubble; assistant turns: open text with the avatar. */
[data-testid="stChatMessage"] {{
  background: transparent !important;
  padding: 0.4rem 0 !important;
}}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {{
  flex-direction: row-reverse;
  margin-left: auto;
  width: fit-content !important;
  max-width: 78%;
}}
[data-testid="stChatMessageAvatarUser"] {{ display: none !important; }}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"])
  [data-testid="stChatMessageContent"] {{
  background: var(--surface-elevated);
  border: 1px solid var(--border);
  border-radius: 20px 20px 6px 20px;
  padding: 0.55rem 1.1rem;
}}
[data-testid="stChatMessageAvatarCustom"] {{
  background: transparent !important;
  border-radius: 0 !important;
  filter: drop-shadow(0 0 6px rgba(56, 189, 248, 0.45));
}}
.st-key-lm-follow-ups {{ gap: 0.5rem; flex-wrap: wrap; margin-top: 0.4rem; }}
.st-key-lm-follow-ups button {{
  border-radius: 999px !important;
  background: var(--surface) !important;
  border: 1px solid var(--border-strong) !important;
  padding: 0.25rem 0.9rem !important;
  min-height: 0 !important;
}}
.st-key-lm-follow-ups button:hover {{ border-color: var(--accent) !important; }}
.st-key-lm-follow-ups button p {{ font-size: 0.88rem !important; }}
/* Widgets follow the page theme (Streamlit's own theme stays dark). */
[data-testid="stBaseButton-secondary"] {{
  background: var(--surface) !important;
  border: 1px solid var(--border-strong) !important;
  color: var(--text) !important;
}}
[data-testid="stBaseButton-secondary"]:hover {{ border-color: var(--accent) !important; }}
[data-testid="stBaseButton-secondary"] p,
[data-testid="stBaseButton-tertiary"] p,
[data-testid="stExpander"] summary,
[data-testid="stExpander"] summary p,
[data-testid="stExpander"] summary svg {{ color: var(--text) !important; }}
[data-testid="stChatInput"] textarea::placeholder {{ color: var(--muted) !important; }}
[data-testid="stStatusWidget"], [data-testid="stExpander"] details {{
  background: var(--surface) !important;
}}
[data-testid="stChatMessage"] [data-testid="stExpander"] details {{
  border-radius: 12px !important;
  border-color: var(--border) !important;
}}
/* Sidebar: brand on top, then navigation; theme switch pinned to the bottom. */
[data-testid="stSidebarContent"] {{
  display: flex;
  flex-direction: column;
  position: relative;
  min-height: 100%;
}}
/* The header only holds the collapse button: float it so the brand starts at the top. */
[data-testid="stSidebarHeader"] {{
  position: absolute;
  top: 0;
  right: 0;
  z-index: 2;
  padding: 0.75rem 0.5rem 0 0 !important;
  height: auto !important;
}}
[data-testid="stSidebarUserContent"] {{
  order: 1;
  padding-top: 1.6rem !important;
  padding-bottom: 0 !important;
}}
[data-testid="stSidebarNav"] {{ order: 2; }}
.st-key-lm-theme-toggle {{
  position: absolute;
  bottom: 1.5rem;
  left: 1.5rem;
  width: auto !important;
}}
.stMarkdown p, [data-testid="stCaptionContainer"] {{
  color: var(--text-secondary);
  font-size: 0.94rem;
}}
[data-testid="stAlert"] > div {{
  background: var(--surface) !important;
  border: 1px solid var(--border);
  border-radius: 14px;
  border-left: 4px solid var(--accent);
}}
[data-testid="stAlert"] p {{
  color: var(--text) !important;
  font-size: 0.95rem !important;
}}
.lm-empty {{
  padding: 1.8rem 2rem;
  margin-top: 1rem;
  position: relative;
  overflow: hidden;
}}
.lm-empty::before {{
  content: "";
  position: absolute;
  inset: 0 auto auto 0;
  height: 3px;
  width: 100%;
  background: linear-gradient(90deg, var(--accent), var(--accent-2), transparent 85%);
}}
.lm-empty-title {{
  font-family: {DISPLAY_FONT};
  font-weight: 700;
  font-size: 1.25rem;
  color: var(--text);
  display: flex;
  align-items: center;
}}
.lm-empty-text {{
  color: var(--text-secondary);
  font-size: 0.96rem;
  line-height: 1.55;
  margin-top: 0.5rem;
  max-width: 72ch;
}}
.lm-chips {{
  display: flex;
  flex-wrap: wrap;
  gap: 0.65rem;
  margin-top: 1.25rem;
}}
.lm-chip {{
  border: 1px solid var(--border-strong);
  border-radius: 999px;
  padding: 0.5rem 1rem;
  font-size: 0.9rem;
  font-weight: 500;
  color: var(--text);
  background: var(--surface-elevated);
}}
.lm-pulse {{
  display: inline-block;
  width: 10px;
  height: 10px;
  border-radius: 50%;
  background: var(--accent);
  margin-right: 0.65rem;
  box-shadow: 0 0 0 0 var(--accent);
  animation: lm-pulse 2.2s infinite;
}}
@keyframes lm-pulse {{
  0% {{ box-shadow: 0 0 0 0 {t.glow_a}; }}
  70% {{ box-shadow: 0 0 0 12px transparent; }}
  100% {{ box-shadow: 0 0 0 0 transparent; }}
}}
[data-testid="stCode"] pre {{
  background: var(--surface) !important;
  border: 1px solid var(--border);
  border-radius: 12px;
  font-size: 0.9rem !important;
}}

@media (max-width: 1100px) {{
  .lm-kpis {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
  .lm-header-right {{ align-items: flex-start; }}
  .lm-note {{ text-align: left; }}
}}
</style>
"""


def altair_config(theme: Theme) -> dict[str, Any]:  # Any: Vega-Lite JSON
    """Vega-Lite config: transparent background, legible >= 13px axes, subtle grid."""
    t = theme
    return {
        "background": "transparent",
        "view": {"stroke": None},
        "font": BODY_FONT,
        "axis": {
            "labelColor": t.text_secondary,
            "titleColor": t.text_secondary,
            "gridColor": t.grid,
            "domain": False,
            "tickColor": t.grid,
            "labelFontSize": MIN_FONT_PX,
            "titleFontSize": MIN_FONT_PX,
            "titleFontWeight": 600,
            "labelPadding": 8,
        },
        "axisX": {"grid": False},
        "axisY": {"tickCount": 4, "ticks": False},
    }
