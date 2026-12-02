"""Exercise the actual offline UI. Optional dependencies: Playwright and Chromium."""
import argparse
import functools
import http.server
import shutil
import threading
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]

class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *_): pass

def check(dest):
    dest.mkdir(parents=True, exist_ok=True)
    handler = functools.partial(QuietHandler, directory=ROOT)
    with http.server.ThreadingHTTPServer(("127.0.0.1",0), handler) as srv:
        server_thread = threading.Thread(target=srv.serve_forever,daemon=True)
        server_thread.start()
        try:
            with sync_playwright() as p:
                executable = shutil.which("chromium") or shutil.which("chromium-browser")
                browser = p.chromium.launch(executable_path=executable, args=["--no-sandbox"])
                for kind, size in [("desktop",{"width":1320,"height":900}),
                                   ("mobile",{"width":390,"height":844})]:
                    page=browser.new_page(viewport=size, reduced_motion="reduce")
                    errors=[]
                    page.on("pageerror", lambda e: errors.append(str(e)))
                    page.goto(f"http://127.0.0.1:{srv.server_port}/")
                    assert page.locator("#irr").inner_text()=="256"
                    ring=page.get_by_role("button",name="Zone 5",exact=True)
                    ring.focus(); page.keyboard.press("Space")
                    assert ring.get_attribute("aria-pressed")=="false"
                    assert page.locator("#irr").inner_text()=="196"
                    page.locator("#probeNm").fill("665")
                    page.locator("#probeMm").fill("80")
                    page.get_by_role("button",name="Measure").click()
                    assert page.locator("#align").inner_text()=="80"
                    assert page.locator("#irr").inner_text()=="196"
                    assert page.evaluate("document.documentElement.scrollWidth === window.innerWidth")
                    page.evaluate("window.scrollTo(0,0)")
                    page.screenshot(path=dest/f"{kind}.png", full_page=True)
                    page.get_by_role("button",name="Close all").click()
                    assert page.locator("#peak").inner_text()=="Flat grid"
                    page.locator("#setup summary").click()
                    page.locator("#startMm").fill("126")
                    page.get_by_role("button",name="Measure").click()
                    assert "exceed" in page.locator("#error").inner_text()
                    page.locator("#startMm").fill("75")
                    page.get_by_role("button",name="Measure").click()
                    assert page.locator("#error").inner_text()==""
                    page.get_by_text("Sampled peaks & model diagnostics",exact=True).click()
                    with page.expect_download() as d:
                        page.locator("#export").click()
                    assert len(Path(d.value.path()).read_text().splitlines())==202
                    assert not errors, errors
                    page.close()
                browser.close()
        finally:
            srv.shutdown()
    print("Desktop 1320×900 + mobile 390×844: keyboard mask, detuning, flat, validation, 201-row CSV, overflow and JS error checks passed.")

if __name__ == "__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("output",type=Path)
    check(ap.parse_args().output)
