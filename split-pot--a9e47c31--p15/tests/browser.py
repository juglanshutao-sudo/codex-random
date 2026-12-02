"""Run from the project directory. Uses installed Playwright and system Chromium."""
import argparse
import tempfile
import functools
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument("--shots", type=Path)
args = parser.parse_args()
if args.shots:
    args.shots.mkdir(parents=True, exist_ok=True)
class QuietServer(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

with ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(QuietServer, directory=ROOT)) as server, sync_playwright() as playwright:
    Thread(target=server.serve_forever, daemon=True).start()
    browser = playwright.chromium.launch(executable_path="/usr/bin/chromium", args=["--no-sandbox","--disable-dev-shm-usage"])
    for width, height, label in [(1280, 824, "desktop"), (390, 844, "mobile")]:
        page = browser.new_page(viewport={"width":width,"height":height}, reduced_motion="reduce")
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(f"http://127.0.0.1:{server.server_port}/")
        page.wait_for_selector("button[data-lot]")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        if args.shots:
            page.screenshot(path=args.shots / f"{label}.png", full_page=True)
        page.get_by_role("button", name="Rules", exact=True).click()
        page.keyboard.press("Escape")
        page.get_by_role("button", name="Defer · 1 seal").click()
        assert "second pick" in page.locator("#eyebrow").inner_text().lower()
        page.locator("[data-lot]").first.click()
        page.get_by_role("button", name="Next round").click()
        page.locator("[data-place='0']").click()
        page.reload()
        assert page.locator("[data-good='0']").inner_text().endswith("Crate A")
        if args.shots and label == "desktop":
            page.screenshot(path=args.shots / "packing.png", full_page=True)
        for _ in range(30):
            if page.get_by_text("Contracts revealed", exact=True).count():
                break
            if page.locator("[data-action='next']").count():
                page.locator("[data-action='next']").click()
            elif page.locator("[data-place]").count():
                for i in range(6):
                    page.locator(f"[data-good='{i}']").click()
                    page.locator(f"[data-place='{i%3}']").click()
                page.locator("[data-action='seal']").click()
            else:
                page.locator("[data-lot]").first.click()
        assert page.get_by_text("Contracts revealed", exact=True).count()
        assert page.locator("#table details").count() == 6
        page.locator("#table details").nth(1).locator("summary").click()
        assert page.get_by_role("heading", name="Open-contract analysis").is_visible()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        if args.shots and label == "desktop":
            page.screenshot(path=args.shots / "strategy.png", full_page=True)
        page.get_by_role("button", name="Replay files").click()
        with page.expect_download() as out:
            page.get_by_role("button", name="Export JSON").click()
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "game.json"
            out.value.save_as(path)
            score = page.locator("#yours").inner_text()
            page.locator("#import").set_input_files(path)
            page.wait_for_selector("dialog", state="hidden")
            assert score == page.locator("#yours").inner_text()
        page.get_by_role("button", name="New game", exact=True).click()
        page.locator("#seed").fill("SECOND-TEST")
        page.get_by_role("button", name="Start game").click()
        assert "SECOND-TEST" in page.locator("#seedLabel").inner_text()
        assert not errors, errors
        print(label, "passed initial board, defer, draft resume, six-round finish, export/import and new seed")
        page.close()
    browser.close()
    server.shutdown()
