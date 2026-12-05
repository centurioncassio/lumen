"""Silent screen take of the demo video, timed by docs/video/narracao.json.

Start the app first (hybrid mode, so the example questions replay recordings):
    LUMEN_LLM_PROVIDER=hybrid uv run streamlit run streamlit_app.py
Then: uv run --with playwright python docs/video/take_guia.py [app_url] [output_dir]
Writes a .webm screen recording (1920x1080) to output_dir
(default: dist/video), ending
on a results card. Each segment holds until its "end" mark in narracao.json.
Needs Google Chrome installed; Playwright drives it.
"""

import html
import json
import subprocess
import sys
import time
from pathlib import Path

from playwright.sync_api import Locator, Page, sync_playwright

APP_URL = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8501"
OUT_DIR = Path(sys.argv[2] if len(sys.argv) > 2 else "dist/video")
SCALE = 1.5  # pointer targets below were laid out for 1280x720
SIZE = {"width": 1920, "height": 1080}
SEGMENTS = json.loads((Path(__file__).parent / "narracao.json").read_text(encoding="utf-8"))
END = {s["id"]: float(s["end"]) for s in SEGMENTS["segments"]}

# Playwright videos do not show the pointer: draw one, with a ring on each click.
CURSOR_JS = """
window.addEventListener('DOMContentLoaded', () => {
  const dot = document.createElement('div');
  dot.style.cssText = 'position:fixed;z-index:2147483647;pointer-events:none;width:18px;'
    + 'height:18px;margin:-9px 0 0 -9px;border-radius:50%;background:rgba(255,255,255,.85);'
    + 'box-shadow:0 0 0 2px rgba(56,189,248,.9),0 2px 8px rgba(0,0,0,.5);left:-40px;top:-40px;'
    + 'transition:transform .12s';
  document.body.appendChild(dot);
  document.addEventListener('mousemove', e => {
    dot.style.left = e.clientX + 'px'; dot.style.top = e.clientY + 'px';
  }, true);
  document.addEventListener('mousedown', () => { dot.style.transform = 'scale(.7)'; }, true);
  document.addEventListener('mouseup', () => { dot.style.transform = ''; }, true);
});
"""

END_CARD = """<!DOCTYPE html><html><head><meta charset="utf-8"><style>
body{margin:0;height:100vh;display:flex;align-items:center;justify-content:center;
background:radial-gradient(900px 500px at 10% -10%,rgba(56,189,248,.18),transparent 60%),#070b14;
color:#e6edf7;font-family:'Segoe UI',system-ui,sans-serif}
.card{text-align:center;transform:scale(1.5)}
.brand{font-size:44px;font-weight:800;letter-spacing:.12em}
.mark{display:inline-block;position:relative;width:46px;height:46px;margin-right:16px;
vertical-align:middle;filter:drop-shadow(0 0 10px rgba(56,189,248,.6))}
.mark i{position:absolute;inset:0;clip-path:polygon(50% 0%,89.09% 18.83%,98.75% 61.13%,
71.69% 95.05%,28.31% 95.05%,1.25% 61.13%,10.91% 18.83%);
background:linear-gradient(135deg,#38bdf8,#818cf8)}
.mark i+i{inset:10%;background:#070b14}
.mark i+i+i{inset:34%;clip-path:none;border-radius:50%;
background:linear-gradient(135deg,#38bdf8,#818cf8)}
.sub{color:#8b9bb4;font-size:20px;margin:6px 0 40px}
.stats{display:flex;gap:28px;justify-content:center;margin-bottom:40px}
.stat{background:#0f1726;border:1px solid #1f2b40;border-radius:16px;padding:20px 30px;
min-width:190px}
.n{font-size:40px;font-weight:800;color:#38bdf8}.l{color:#8b9bb4;font-size:16px;margin-top:4px}
.cta{font-size:22px;color:#e6edf7}
.credit{font-size:13px;color:#64748b;margin-top:22px}
</style></head><body><div class="card">
<div class="brand"><span class="mark"><i></i><i></i><i></i></span>LUMEN</div>
<div class="sub">Pergunte aos dados em português. Números auditáveis.</div>
<div class="stats">
<div class="stat"><div class="n">82%</div><div class="l">acerto do chat atual</div></div>
<div class="stat"><div class="n">55%</div><div class="l">versão anterior</div></div>
<div class="stat"><div class="n">13</div><div class="l">checks de qualidade</div></div>
</div>
<div class="cta">ADRs · CI · revisão em todo PR — link nos comentários</div>
<div class="credit">Narração gerada por IA (Gemini TTS)</div>
</div></body></html>"""


ENGINEERING_CSS = """
body{margin:0;height:100vh;display:flex;flex-direction:column;justify-content:center;
background:radial-gradient(900px 500px at 10% -10%,rgba(56,189,248,.18),transparent 60%),#070b14;
color:#e6edf7;font-family:'Segoe UI',system-ui,sans-serif;padding:0 70px;box-sizing:border-box}
h1{font-size:46px;margin:0 0 34px;font-weight:800}h1 span{color:#38bdf8}
.cols{display:grid;grid-template-columns:minmax(0,1.3fr) minmax(0,1.2fr) minmax(0,.9fr);gap:26px}
.panel{background:#0f1726;border:1px solid #1f2b40;border-radius:18px;padding:24px 26px;
opacity:0;transform:translateY(16px);animation:in .6s ease forwards}
.panel:nth-child(2){animation-delay:2.6s}.panel:nth-child(3){animation-delay:5.2s}
@keyframes in{to{opacity:1;transform:none}}
h2{font-size:22px;margin:0 0 16px;color:#8b9bb4;font-weight:600}
.row{font-size:19px;padding:7px 0;border-top:1px solid #1a2436;white-space:nowrap;
overflow:hidden;text-overflow:ellipsis}.row:first-of-type{border-top:0}
.ok{color:#34d399;font-weight:700;margin-right:10px}.num{color:#38bdf8;margin-right:10px}
.term{font-family:Consolas,monospace;font-size:19px;line-height:1.7;color:#cbd5e1}
"""


def engineering_card() -> str:
    """Behind-the-screen slide built from live repo data: PRs, ADRs and the quality gates."""

    def sh(*args: str) -> str:
        return subprocess.run(
            args, check=True, capture_output=True, text=True, encoding="utf-8"
        ).stdout

    prs = json.loads(
        sh(
            "gh", "pr", "list", "--state", "merged", "--limit", "7",
            "--json", "number,title,statusCheckRollup",
        )
    )  # fmt: skip
    pr_rows = "".join(
        f'<div class="row"><span class="ok">✓ CI</span><span class="num">#{p["number"]}</span>'
        f"{html.escape(p['title'])}</div>"
        for p in prs
        if all(c.get("conclusion") == "SUCCESS" for c in p["statusCheckRollup"])
    )
    adr_dir = Path(__file__).parent.parent / "adr"
    adrs = [a for a in sorted(adr_dir.glob("[0-9]*.md")) if a.name != "0000-template.md"]
    titles = [a.read_text(encoding="utf-8").splitlines()[0].lstrip("# ") for a in adrs]
    adr_rows = "".join(f'<div class="row">{html.escape(t)}</div>' for t in titles[-7:])
    gates = [
        ("ruff check", ["uv", "run", "ruff", "check", "-q"]),
        ("mypy --strict", ["uv", "run", "mypy", "--strict", "src", "tests", "streamlit_app.py"]),
        ("pytest", ["uv", "run", "pytest", "-q"]),
    ]
    term = []
    for name, cmd in gates:
        out = sh(*cmd).strip().splitlines()
        term.append(f"<div><span class='num'>$</span>{name}</div>")
        term.append(
            f"<div class='ok'>{html.escape(out[-1] if out else 'All checks passed!')}</div>"
        )
    return (
        f"<!DOCTYPE html><html><head><meta charset='utf-8'><style>{ENGINEERING_CSS}</style>"
        "</head><body><h1>Por trás da tela: <span>engenharia de produção</span></h1>"
        f"<div class='cols'><div class='panel'><h2>Pull requests: CI + revisão</h2>{pr_rows}"
        f"</div><div class='panel'><h2>{len(titles)} decisões em ADR</h2>{adr_rows}</div>"
        f"<div class='panel term'><h2>Gates de qualidade</h2>{''.join(term)}</div></div>"
        "</body></html>"
    )


def hold(page: Page, seconds: float) -> None:
    page.wait_for_timeout(max(0.0, seconds) * 1000)


def glide(page: Page, x: float, y: float) -> None:
    page.mouse.move(x, y, steps=30)


def smooth_scroll_to(page: Page, target: Locator, block: str = "center") -> None:
    target.evaluate(f"e => e.scrollIntoView({{block: '{block}', behavior: 'smooth'}})")
    hold(page, 0.9)


def glide_click(page: Page, target: Locator) -> None:
    # In view and not covered (e.g. by the sticky chat input): the center hits the target.
    in_view = (
        "e => { const r = e.getBoundingClientRect();"
        " const hit = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);"
        " return r.top >= 0 && r.bottom <= innerHeight && hit !== null && e.contains(hit) }"
    )
    if not target.is_visible() or not target.evaluate(in_view):
        smooth_scroll_to(page, target)
    box = target.bounding_box()
    if box is None:
        raise RuntimeError("target is not visible")
    glide(page, box["x"] + min(box["width"] / 2, 160), box["y"] + box["height"] / 2)
    hold(page, 0.25)
    page.mouse.down()
    page.mouse.up()


def ask(page: Page, question: str) -> None:
    glide_click(page, page.get_by_text(question))
    page.wait_for_selector(".st-key-lm-follow-ups", timeout=120_000)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    engineering = engineering_card()  # gates run before recording starts
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome")
        context = browser.new_context(
            viewport=SIZE, record_video_dir=OUT_DIR, record_video_size=SIZE
        )
        context.add_init_script(CURSOR_JS)
        page = context.new_page()
        recording_start = time.monotonic()
        page.goto(APP_URL)
        page.wait_for_selector(".lm-title", timeout=120_000)
        hold(page, 1.5)  # fonts and charts settle; trimmed by the assembly script
        start = time.monotonic()
        (OUT_DIR / "take_offset.txt").write_text(f"{start - recording_start:.3f}")

        def until(segment: str) -> None:
            hold(page, END[segment] - (time.monotonic() - start))

        glide(page, 640 * SCALE, 420 * SCALE)
        until("gancho")

        points = ((420, 170), (640, 170), (860, 170), (520, 400), (1000, 400))
        step = (END["dados"] - END["gancho"]) / len(points)
        for i, (x, y) in enumerate(points):
            glide(page, x * SCALE, y * SCALE)
            hold(page, END["gancho"] + step * (i + 1) - (time.monotonic() - start))

        glide_click(page, page.get_by_text("Qualidade", exact=True))
        page.wait_for_selector("text=Os dados são confiáveis?", timeout=60_000)
        glide(page, 760 * SCALE, 420 * SCALE)
        until("qualidade")

        glide_click(page, page.get_by_text("Chat", exact=True))
        page.wait_for_selector(".lm-hero-title", timeout=60_000)
        hold(page, 1.0)
        ask(page, "Qual foi a receita de cada mês em 2017?")
        until("chat")

        audit = page.get_by_text("Ver como calculei").first
        glide_click(page, audit)
        hold(page, 0.6)
        smooth_scroll_to(page, audit, block="start")  # show the query that was run
        until("auditoria")

        glide_click(page, page.get_by_text("Nova conversa"))
        page.wait_for_selector(".lm-hero-title", timeout=60_000)
        ask(page, "Qual estado tem o maior ticket médio?")
        until("ticket")

        page.set_content(engineering)
        until("engenharia")

        page.set_content(END_CARD)
        until("fechamento")

        context.close()  # the video file is written on close
        browser.close()
    print(f"Take saved under {OUT_DIR.resolve()}")


if __name__ == "__main__":
    main()
