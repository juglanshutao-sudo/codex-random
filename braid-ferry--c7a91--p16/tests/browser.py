"""Exercise the public interface. Run with Python Playwright and system Chromium."""
import functools
import json
import os
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import threading
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
evidence = root / "evidence"
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass
server = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(root)))
threading.Thread(target=server.serve_forever, daemon=True).start()
origin = f"http://127.0.0.1:{server.server_port}/"
results = []
def ok(name):
    results.append(name)
try:
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM", "/usr/bin/chromium"), args=["--no-sandbox"])
        p = browser.new_page(viewport={"width":1440, "height":900}, device_scale_factor=1)
        errors = []
        p.on("pageerror", lambda err: errors.append(str(err)))
        p.goto(origin)
        p.get_by_role("heading", name="Switchback Strait").wait_for()
        p.screenshot(path=str(evidence/"desktop.png"), animations="disabled")
        p.get_by_role("button",name="Braid slide at crossings 1–3").click()
        p.reload()
        assert p.locator("#used").inner_text()=="1 / 4"
        p.locator("#word [data-slot='3']").focus()
        p.keyboard.press("Enter")
        p.get_by_role("button",name="Cancel pair at crossings 4–5").click()
        assert "Sail to Ebb Channel" in p.locator("#actions").inner_text()
        ok("Keyboard selection; legal slide and cancellation win; page reload restores the first move.")
        with p.expect_download() as dl:
            p.get_by_role("button",name="Export certificate").click()
        downloaded=json.loads(Path(dl.value.path()).read_text())
        assert downloaded["states"][-1]==[2,1,2] and len(downloaded["moves"])==2
        p.get_by_role("button",name="Verify a certificate").click()
        tampered={**downloaded, "states":[[],*downloaded["states"][1:]]}
        p.locator("#cert-file").set_input_files({"name":"bad.json","mimeType":"application/json","buffer":json.dumps(tampered).encode()})
        p.get_by_text("Rejected.",exact=False).wait_for()
        p.locator("#cert-file").set_input_files({"name":"good.json","mimeType":"application/json","buffer":json.dumps(downloaded).encode()})
        p.get_by_text("Verified certificate",exact=True).wait_for()
        p.get_by_role("button",name="Next →").click()
        p.get_by_role("button",name="Next →").click()
        assert "Step 2 of 2" in p.locator("#dialog-body").inner_text()
        assert p.get_by_role("button",name="Next →").is_disabled()
        p.keyboard.press("Escape")
        ok("Browser download round-trips into verification and replay; altered intermediate word is rejected.")
        p.locator("#undo").click()
        assert p.get_by_role("button",name="Best certificate").is_visible()
        p.get_by_role("button",name="Restart",exact=False).click()
        p.locator("#confirm-reset").click()
        assert p.locator("#used").inner_text()=="0 / 4"
        p.get_by_role("button",name="Route book").click()
        p.get_by_role("button",name="05 Tidal Lock",exact=False).click()
        p.get_by_role("button",name="Hint",exact=False).click()
        assert p.locator("#gap").input_value()=="0" and p.locator("#pair").input_value()=="-2"
        p.get_by_role("button",name="Insert pair",exact=True).click()
        p.locator("#drawing [data-slot='2']").click()
        p.get_by_role("button",name="Braid slide at crossings 2–4").click()
        p.locator("#drawing [data-slot='4']").click()
        p.get_by_role("button",name="Cancel pair at crossings 4–5").click()
        p.get_by_role("button",name="Replay moves").click()
        p.get_by_role("button",name="Next →").click()
        p.screenshot(path=str(evidence/"replay.png"), animations="disabled")
        p.keyboard.press("Escape")
        ok("Restart, retained best, route book, insertion hint, three-move Tidal Lock crossing, chart hit targets and replay.")
        mobile=browser.new_context(viewport={"width":390,"height":844},device_scale_factor=1,is_mobile=True,has_touch=True).new_page()
        mobile.goto(origin)
        mobile.get_by_role("heading",name="Switchback Strait").wait_for()
        mobile.screenshot(path=str(evidence/"mobile.png"), animations="disabled")
        assert mobile.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        mobile.locator("#word [data-slot='4']").tap()
        mobile.get_by_role("button",name="Cancel pair at crossings 4–5").tap()
        mobile.get_by_role("button",name="Braid slide at crossings 1–3").tap()
        assert "Sail to Ebb Channel" in mobile.locator("#actions").inner_text()
        mobile.get_by_role("button",name="Field guide").tap()
        assert mobile.get_by_text("Reading a braid").is_visible()
        ok("390×844 without horizontal overflow; touch completes alternative shortest route and opens guide.")
        assert not errors, errors
        print(json.dumps({"checks":results,"browser":browser.version,"desktop":[1440,900],"mobile":[390,844],"uncaughtPageErrors":errors},indent=2))
        browser.close()
finally:
    server.shutdown()
