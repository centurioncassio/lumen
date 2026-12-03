"""Silent guide take of the demo video, following docs/video/roteiro.md.

Start the app first (hybrid mode, so the example questions replay recordings):
    LUMEN_LLM_PROVIDER=hybrid uv run streamlit run streamlit_app.py
Then: uv run --with playwright python docs/video/take_guia.py [app_url] [output_dir]
Writes a .webm screen recording (1280x720) to output_dir (default: dist/video).
Covers 0:00-2:05; the README/GitHub part (2:05-2:40) is recorded by hand (private repo).
Needs Google Chrome installed; Playwright drives it.
"""

import sys
import time
from pathlib import Path

from playwright.sync_api import Page, sync_playwright

APP_URL = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8501"
OUT_DIR = Path(sys.argv[2] if len(sys.argv) > 2 else "dist/video")
SIZE = {"width": 1280, "height": 720}


def hold(page: Page, seconds: float) -> None:
    page.wait_for_timeout(seconds * 1000)


def ask(page: Page, question: str) -> None:
    page.get_by_text(question).click()
    page.wait_for_selector(".st-key-lm-follow-ups", timeout=120_000)
    page.mouse.move(640, 360)
    page.mouse.wheel(0, -5000)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome")
        context = browser.new_context(
            viewport=SIZE, record_video_dir=OUT_DIR, record_video_size=SIZE
        )
        page = context.new_page()

        page.goto(APP_URL)  # 0:00 problem, dashboard still
        page.wait_for_selector(".lm-title", timeout=120_000)
        start = time.monotonic()

        def until(mark_s: float) -> None:  # hold until the roteiro timestamp
            hold(page, max(0.0, mark_s - (time.monotonic() - start)))

        until(15)
        for i, (x, y) in enumerate(((420, 170), (640, 170), (860, 170), (520, 400), (1000, 400))):
            page.mouse.move(x, y, steps=25)  # 0:15 KPIs
            until(15 + 6 * (i + 1))

        page.get_by_text("Qualidade", exact=True).click()  # 0:45 quality
        page.wait_for_selector("text=Os dados são confiáveis?", timeout=60_000)
        until(60)

        page.get_by_text("Chat", exact=True).click()  # 1:00 assistant
        page.wait_for_selector(".lm-hero-title", timeout=60_000)
        hold(page, 3)
        ask(page, "Qual foi a receita de cada mês em 2017?")
        until(95)
        page.get_by_text("Ver como calculei").first.click()  # 1:35 audit trail
        until(110)

        page.get_by_text("Nova conversa").click()  # 1:50 second question
        page.wait_for_selector(".lm-hero-title", timeout=60_000)
        ask(page, "Qual estado tem o maior ticket médio?")
        until(125)

        context.close()  # the video file is written on close
        browser.close()
    print(f"Take saved under {OUT_DIR.resolve()}")


if __name__ == "__main__":
    main()
