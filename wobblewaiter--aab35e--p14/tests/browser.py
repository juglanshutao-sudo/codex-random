"""End-to-end checks in real Chrome; starts its own subpath HTTP server by default."""
import argparse
import functools
import json
import os
import shutil
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
KEYS = {"L": "ArrowLeft", "R": "ArrowRight", "W": "w", "F": "f", "T": "t", "S": "s", "C": "c"}
ROUTES = json.loads((ROOT / "routes.js").read_text(encoding="utf-8").split("const Recordings = ", 1)[1].split(";\n", 1)[0])
EXPECTED = {"safe": [65, 70, 70, 100], "high": [81, 86, 102, 132]}


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass


def beat(page):
    return int(page.locator("#actions").get_attribute("data-beat"))


def play(page, seq, tap=False):
    for action in seq:
        before = beat(page)
        if tap:
            page.locator(f'[data-action="{action}"]').tap()
        else:
            page.keyboard.press(KEYS[action])
        assert beat(page) == before + 1, (before, action, page.locator("#feedback").inner_text())


def fitting(page):
    return page.evaluate("""() => document.documentElement.scrollWidth <= window.innerWidth &&
        [...document.querySelectorAll('#actions button:not([hidden]), nav button')].every(el => {
          const b = el.getBoundingClientRect();
          return b.width >= 35 && b.height >= 39 && b.left >= 0 && b.right <= innerWidth + 1;
        })""")


def shot(page, out, name):
    page.evaluate("document.fonts.ready")
    page.wait_for_timeout(300)
    page.screenshot(path=str(out / name), full_page=True)


def run(url, out, chrome):
    out.mkdir(parents=True, exist_ok=True)
    pages = []
    errors = []
    def observe(page):
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        page.on("response", lambda r: errors.append(f"{r.status} {r.url}") if r.status >= 400 and "favicon.ico" not in r.url else None)
        page.goto(url, wait_until="networkidle")
        page.locator('[data-action="F"]').wait_for()
        pages.append(page)
    with sync_playwright() as session:
        browser = session.chromium.launch(headless=True, executable_path=chrome, args=["--no-sandbox", "--disable-dev-shm-usage"])
        desktop = browser.new_page(viewport={"width": 1440, "height": 960}, device_scale_factor=1)
        observe(desktop)
        assert desktop.title().startswith("会晃的夜宵") and fitting(desktop)
        assert desktop.locator("#positions .position").count() == 3
        desktop.keyboard.press("ArrowLeft")
        assert beat(desktop) == 0 and "边沿" in desktop.locator("#feedback").inner_text()
        desktop.locator("#help").click()
        desktop.keyboard.press("f")
        assert beat(desktop) == 0 and desktop.locator("dialog").is_visible()
        desktop.keyboard.press("Escape")
        play(desktop, "WW")
        assert "余 1 拍" in desktop.locator("#positions .position").first.inner_text()
        shot(desktop, out, "desktop.png")
        play(desktop, "FFRRT")
        desktop.keyboard.press("f")
        assert beat(desktop) == 7 and "双手端着盘" in desktop.locator("#feedback").inner_text()
        desktop.locator("#restart").click()
        assert beat(desktop) == 0
        play(desktop, "FFRRTWWW")
        assert desktop.locator('[data-action="T"]').inner_text().startswith("退盘")
        assert "按 T 退盘" in desktop.locator("#feedback").inner_text()
        shot(desktop, out, "recovery.png")
        play(desktop, "TLTLSC")
        assert "1 份送达" in desktop.locator("#ending").inner_text()
        assert "失单已退盘" in desktop.locator("#ending").inner_text()
        assert desktop.locator("#score").inner_text() == "35"
        # Branch from the participant's own 35-point recording at a chosen time.
        desktop.locator("#review").click()
        seek = desktop.locator("#seek")
        seek.focus()
        seek.press("Home")
        for _ in range(5):
            seek.press("ArrowRight")
        assert beat(desktop) == 5
        desktop.locator("#fork").click()
        assert "保留前 5 拍" in desktop.locator("#branch-caption").inner_text()
        desktop.locator("#discard").click()
        assert beat(desktop) == 14 and desktop.locator("#score").inner_text() == "35"
        desktop.locator("#review").click()
        for _ in range(5):
            desktop.locator("#replay-next").click()
        desktop.locator("#fork").click()
        play(desktop, ROUTES["safe"][0][5:])
        comparison = desktop.locator("#comparison")
        assert "首次分歧在第 7 拍" in comparison.inner_text()
        assert "原本候拍，改演端送" in comparison.inner_text()
        assert "原本 · 35 分" in comparison.inner_text() and "改演 · 65 分" in comparison.inner_text()
        assert "月牙 退盘失单" in comparison.inner_text() and "月牙 送达" in comparison.inner_text()
        assert desktop.locator("#best").inner_text() == "65"
        shot(desktop, out, "comparison.png")
        desktop.reload(wait_until="networkidle")
        desktop.locator("#takes summary").click()
        desktop.get_by_role("button", name="上次改演对照", exact=True).click()
        assert "首次分歧在第 7 拍" in comparison.inner_text()
        comparison.get_by_role("button", name="重看原本").click()
        seek.focus()
        seek.press("End")
        assert beat(desktop) == 14 and desktop.locator("#score").inner_text() == "35"
        assert desktop.locator("#fork").is_disabled()
        desktop.locator("#replay-return").click()
        assert beat(desktop) == 0 and desktop.locator("#best").inner_text() == "65"
        assert comparison.is_visible()
        desktop.locator('[data-act="1"]').click()
        play(desktop, "WWWWW")
        assert "盘已碎" in desktop.locator("#orders li").first.inner_text()
        status = desktop.locator("#feedback").inner_text().split("下一单")[-1]
        assert "水纹" in status and "月牙" not in status
        play(desktop,"RRTWWWWWWWSC")
        assert desktop.locator("#score").inner_text() == "31"
        for kind, scores in EXPECTED.items():
            for i, (seq, wanted) in enumerate(zip(ROUTES[kind], scores)):
                if i == 0:
                    desktop.locator('[data-act="0"]').click()
                else:
                    desktop.locator("#continue").click()
                play(desktop, seq)
                assert desktop.locator("#ending").is_visible()
                assert int(desktop.locator("#score").inner_text()) == wanted
                assert ("安稳的夜宵" if kind == "safe" else "全桌笑弯了腰") in desktop.locator("#ending").inner_text()
                frozen = beat(desktop)
                desktop.keyboard.press("w")
                assert beat(desktop) == frozen
            assert f"合计 {sum(scores)} 分" in desktop.locator("#season").inner_text()
        shot(desktop, out, "curtain.png")
        desktop.locator("#review").click()
        for _ in ROUTES["high"][3]:
            desktop.locator("#replay-next").click()
        assert desktop.locator("#replay-next").is_disabled()
        assert "全桌笑弯了腰" in desktop.locator("#ending").inner_text()
        desktop.locator("#replay-return").click()
        desktop.reload(wait_until="networkidle")
        assert desktop.locator("#best").inner_text() == "81"
        desktop.locator("#takes summary").click()
        desktop.get_by_role("button", name="错过休止", exact=True).click()
        for _ in ROUTES["miss"][0]:
            desktop.locator("#replay-next").click()
        assert "散场的空椅" in desktop.locator("#ending").inner_text() and "仍在手中" in desktop.locator("#ending").inner_text()
        desktop.locator("#replay-return").click()
        assert beat(desktop) == 0 and desktop.locator("#best").inner_text() == "81"

        mobile = browser.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=1, is_mobile=True, has_touch=True, reduced_motion="reduce")
        observe(mobile)
        mobile.locator('[data-act="3"]').tap()
        assert fitting(mobile) and mobile.locator(".position").count() == 5
        play(mobile, "WWF", tap=True)
        assert "已托住" in mobile.locator("#positions").inner_text()
        shot(mobile, out, "mobile.png")
        play(mobile, ROUTES["high"][3][3:], tap=True)
        assert "132 分" in mobile.locator("#ending").inner_text()
        mobile.locator("#review").tap()
        for _ in range(17):
            mobile.locator("#replay-next").tap()
        assert "台位 5 折扇 · 余 1 拍" in mobile.locator("#cue-strip").inner_text()
        assert "星花 → 台位 3" in mobile.locator("#cue-strip").inner_text()
        shot(mobile, out, "mobile-replay.png")
        mobile.locator("#replay-return").tap()
        assert beat(mobile) == 27 and mobile.locator("#best").inner_text() == "132"
        for width in [320, 360, 670, 700, 960]:
            mobile.set_viewport_size({"width": width, "height": 800})
            mobile.locator('[data-act="3"]').tap()
            assert fitting(mobile), f"overflow or clipped control at {width}px"
        assert not errors, errors
        version = browser.version
        browser.close()
    result = {"browser": version, "desktop": "1440x960", "touch": "390x844", "screenshots": ["desktop.png", "mobile.png", "curtain.png", "recovery.png", "comparison.png", "mobile-replay.png"], "viewport_widths": [320, 360, 390, 670, 700, 960, 1440], "route_scores": EXPECTED, "unchanged_after_replay": True, "user_fork": {"chosen_after": 5, "first_divergence": 7, "scores": [35,65], "missed_orders": [1,0]}, "failed_window_recovery": {"first_act": 35, "second_act": 31}, "page_errors": errors}
    (out / "browser-result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=ROOT / "artifacts")
    parser.add_argument("--url", help="Existing URL of index.html or directory, including trailing slash")
    parser.add_argument("--chrome", default=os.environ.get("CHROME_BIN") or shutil.which("google-chrome") or shutil.which("chromium") or shutil.which("chromium-browser"))
    args = parser.parse_args()
    if args.url:
        run(args.url, args.out, args.chrome)
        return
    handler = functools.partial(QuietHandler, directory=str(ROOT.parent))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            url = f"http://127.0.0.1:{server.server_port}/{quote(ROOT.name)}/"
            run(url, args.out, args.chrome)
        finally:
            server.shutdown()
            thread.join()


if __name__ == "__main__":
    main()
