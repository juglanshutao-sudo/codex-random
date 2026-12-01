"""Run browser acceptance from this directory; provide an output directory."""
import argparse
import json
import tempfile
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

def check(out):
    out.mkdir(parents=True, exist_ok=True)
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=Path(__file__).parent))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}/"
    errors = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path="/usr/bin/chromium", args=["--no-sandbox"])
            desktop=browser.new_page(viewport={"width":1280,"height":900}, accept_downloads=True)
            desktop.on("pageerror",lambda e:errors.append(str(e)))
            desktop.goto(url);desktop.wait_for_selector("canvas")
            desktop.screenshot(path=out/"desktop.png",full_page=True)
            actions=["walk:ford","camp","deliver","walk:hut","walk:mill","deliver","walk:pier","deliver"]
            for i,action in enumerate(actions):
                desktop.locator(f'[data-action="{action}"]').click()
                if i==2:
                    desktop.reload()
                    assert desktop.locator("#progress").inner_text()=="1/3"
            assert "379 points" in desktop.locator(".end").inner_text()
            assert desktop.locator(".scoring dd").all_text_contents()==["300","50","25","4"]
            assert not desktop.locator(".forecast").is_visible()
            desktop.screenshot(path=out/"finished.png",full_page=True)
            with desktop.expect_download() as event:
                desktop.locator("#export").click()
            with tempfile.TemporaryDirectory() as temp:
                file=Path(temp)/"replay.json"
                event.value.save_as(file)
                journal=json.loads(file.read_text())
                assert journal["actions"]==actions and journal["score"]==379
                (out/"winning-journey.json").write_text(file.read_text())
                desktop.locator("#replay").click()
                assert desktop.locator("#watch").inner_text()=="0 / 15"
                desktop.locator("#journeys").click()
                desktop.locator("#importfile").set_input_files(file)
                assert "Mail aboard" in desktop.locator(".end").inner_text()
            desktop.locator("#replay").click()
            assert "379 points" in desktop.locator(".target").inner_text()
            lower=[*actions[:4],"camp",*actions[4:]]
            for action in lower:
                desktop.locator(f'[data-action="{action}"]').click()
            assert "-5 points" in desktop.locator(".comparison").inner_text()
            desktop.reload()
            assert "Seed best · 379" in desktop.locator(".comparison").inner_text()
            assert desktop.locator(".comparison tbody td").all_text_contents()==["374","379","11","10","4","4"]
            desktop.locator(".comparison summary").click()
            assert "Crow Bothy" in desktop.locator(".comparison details").inner_text()
            desktop.screenshot(path=out/"comparison.png",full_page=True)
            desktop.locator("#replay").click()
            higher=[*actions[:7],"camp",*actions[7:]]
            for action in higher:
                desktop.locator(f'[data-action="{action}"]').click()
            assert "+1 point compared" in desktop.locator(".comparison").inner_text()
            desktop.reload()
            assert desktop.locator(".comparison tbody td").all_text_contents()==["380","379","11","10","10","4"]
            mobile=browser.new_page(viewport={"width":390,"height":844},is_mobile=True,has_touch=True)
            mobile.on("pageerror",lambda e:errors.append(str(e)))
            mobile.goto(url);mobile.locator('[data-action="walk:ford"]').tap()
            mobile.screenshot(path=out/"mobile.png",full_page=True)
            assert mobile.evaluate("document.documentElement.scrollWidth===innerWidth")
            mobile.locator("#guide").tap()
            assert mobile.locator("dialog[open]").count()==1
            mobile.locator("#close").tap()
            mobile.locator("#journeys").tap()
            mobile.locator("#seedinput").fill("BIRCH-2")
            mobile.locator("#seedform button").tap()
            assert mobile.locator("#place").inner_text()=="Alder Post"
            while not mobile.locator(".end").count():
                loc=mobile.locator(".trail.risk")
                (loc.first if loc.count() else mobile.locator(".trail").first).tap()
            loss=mobile.locator(".end").inner_text()
            assert "Stranded" in loss or "sailed" in loss
            assert not errors,errors
            print(f"Chromium {browser.version}; 1280x900 and touch 390x844; 8 actions → 379; reload/import/export/replay/new seed/guide passed; mobile loss: {loss.splitlines()[0]}; seed best 379 → 374 (−5) → 380 (+1), comparison retained after reload; horizontal overflow false; page errors 0")
            browser.close()
    finally:
        server.shutdown()

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("output",type=Path)
    check(parser.parse_args().output)
