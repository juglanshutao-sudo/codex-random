"""Check the interactive catalogue in a real browser, on desktop and mobile."""
import json
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright

BASE = Path(__file__).resolve().parent
ROOT = BASE.parents[2]
BATCH = BASE.name
PAGE = f"/_lab/batches/{BATCH}/index.html"


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def main():
    problems = []
    results = []
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(ROOT)))
    Thread(target=server.serve_forever, daemon=True).start()
    evidence = ROOT / "_lab" / "batches" / BATCH / "showcase"
    evidence.mkdir(exist_ok=True)
    url = f"http://127.0.0.1:{server.server_port}{PAGE}"
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path="/usr/bin/chromium",
                                        args=["--no-sandbox", "--disable-dev-shm-usage"])
            for name, width, height in [("desktop", 1280, 900), ("mobile", 390, 844)]:
                page = browser.new_page(viewport={"width": width, "height": height},
                                        is_mobile=name == "mobile", has_touch=name == "mobile")
                page.on("pageerror", lambda exc: problems.append(str(exc)))
                page.goto(url+"#P13")
                page.wait_for_function("document.querySelector('figure img')?.naturalWidth > 0")
                assert page.locator(".row").count() == 16
                page.screenshot(path=evidence / (name+".png"), full_page=True)
                page.locator("#category").select_option(label="实用软件")
                assert page.locator(".row").count() == 4
                page.locator("#query").fill("晶胞")
                assert page.locator(".row").count() == 1
                assert page.locator("#slot").inner_text() == "P07"
                page.locator("#query").fill("no-match-874")
                assert page.locator("#detail").is_hidden()
                page.locator("#query").fill("")
                page.locator("#category").select_option(value="")
                page.locator("button[data-slot=P14]").click()
                player = page.locator("audio")
                player.evaluate("(a) => a.play()")
                page.wait_for_function("document.querySelector('audio').currentTime > 0.25")
                duration = player.evaluate("(a) => { a.pause(); return a.duration; }")
                assert 36 < duration < 37, duration
                page.locator("button[data-slot=P15]").click()
                page.wait_for_function("document.querySelector('figure img')?.naturalWidth > 0")
                assert page.locator("#slot").inner_text() == "P15"
                assert page.locator("body").evaluate("(b)=>b.scrollWidth <= window.innerWidth")
                link = page.get_by_role("link", name="打开演示")
                link.click()
                page.wait_for_selector("#object")
                results.append(dict(viewport=name,width=width,height=height,
                                    slots=16,query="P07",launched="P15",audio_seconds=duration,errors=list(problems)))
                page.close()
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
    assert not problems
    (evidence/"checks.json").write_text(json.dumps(results,indent=2)+"\n")
    print(json.dumps(results))


if __name__ == "__main__":
    main()
