"""Exercise actual dispatches, filing, rereading and browser persistence."""
import argparse
import json
import shutil
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument("--output", type=Path, default=ROOT / "evidence")
parser.add_argument("--chromium", default="chromium")
options = parser.parse_args()
options.output.mkdir(parents=True, exist_ok=True)
errors = []

def action(page, key):
    return page.locator(f'[data-action="{key}"]')

def dispatch(page, route):
    for i, recipient in enumerate(route):
        if page.locator("#date").inner_text() == "21 June 1984":
            assert "booth opens tomorrow" in page.locator("#leaf").inner_text()
        action(page, "send-" + recipient).click()
        assert "A letter from" in page.locator("#leaf h2").inner_text()
        if i == 0:
            page.reload()
            assert "A letter from" in page.locator("#leaf h2").inner_text()
        action(page, "next").click()

class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=ROOT))
Thread(target=server.serve_forever, daemon=True).start()
url = f"http://127.0.0.1:{server.server_port}/index.html"
with sync_playwright() as runtime:
    browser = runtime.chromium.launch(executable_path=shutil.which(options.chromium),
                                      args=["--no-sandbox"])
    desktop = browser.new_context(viewport={"width": 1360, "height": 900})
    page = desktop.new_page()
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(url)
    assert page.locator("#date").inner_text() == "18 June 1984"
    assert "On Friday the listening booth opens" in page.locator("#leaf").inner_text()
    page.screenshot(path=options.output / "desktop.png", full_page=True)
    action(page,"send-orla").focus()
    page.keyboard.press("Enter")
    assert "white stuff" in page.locator("#leaf").inner_text()
    page.locator("#ledger").click()
    action(page,"read-0").click()
    assert "white stuff" in page.locator("#drawer-body").inner_text()
    page.keyboard.press("Escape")
    action(page,"next").click()
    dispatch(page, ["may","orla","may"])
    assert page.locator("#date").inner_text() == "22 June 1984"
    assert "at noon today" in page.locator("#leaf").inner_text()
    assert action(page,"file-table").count() == 1
    assert action(page,"file-return").count() == 0
    action(page,"file-listen").click()
    assert "An hour of crockery" == page.locator("#leaf h2").inner_text()
    endings = [page.locator("#leaf .prose").inner_text()]
    page.screenshot(path=options.output / "ending-listen.png", full_page=True)
    action(page,"new").click()
    dispatch(page, ["orla","may","ivo","ivo"])
    action(page,"file-return").click()
    assert "One parcel collected" == page.locator("#leaf h2").inner_text()
    endings.append(page.locator("#leaf .prose").inner_text())
    page.screenshot(path=options.output / "ending-return.png", full_page=True)
    page.reload()
    action(page,"cabinet").click()
    assert page.locator('[data-action^="past-"]').count() == 2
    action(page,"past-0").click()
    assert "An hour of crockery" in page.locator("#drawer-body").inner_text()
    action(page,"read-2").click()
    assert "marry the cut" in page.locator("#drawer-body").inner_text()
    # Branch from the third exhibit of the first sealed file, retaining the first two.
    action(page, "branch-2").click()
    assert page.locator("#leaf h2").inner_text() == "The split cloakroom ticket"
    assert "sent this original to Orla Vale" in page.locator(".branch-note").inner_text()
    page.screenshot(path=options.output / "branch.png", full_page=True)
    page.locator("#ledger").click()
    assert page.locator("#drawer-body .custody dd").all_text_contents() == ["Leader strip", "Supper tally", "No originals"]
    page.keyboard.press("Escape")
    action(page,"send-ivo").click()
    page.reload()
    assert "Ivo Reed" in page.locator("#leaf h2").inner_text()
    # Starting a second branch stores the interrupted reading in the cabinet.
    page.locator("#shelf").click()
    action(page,"past-1").click()
    action(page,"read-3").click()
    action(page,"branch-3").click()
    page.locator("#shelf").click()
    action(page,"resume-0").click()
    assert "Ivo Reed" in page.locator("#leaf h2").inner_text()
    action(page,"next").click()
    dispatch(page, ["may"])
    assert not action(page,"file-listen").count()
    action(page,"file-table").click()
    assert page.locator("#leaf h2").inner_text() == "The thirteenth saucer"
    page.reload()
    action(page,"cabinet").click()
    assert page.locator('[data-action^="past-"]').count() == 3
    action(page,"past-0").click()
    assert "An hour of crockery" in page.locator("#drawer-body").inner_text()
    page.keyboard.press("Escape")
    action(page, "new").click()
    dispatch(page, ["may","may","may","may"])
    action(page,"file-hold").click()
    before = page.evaluate("""() => JSON.parse(localStorage.getItem('bell-house.ninth.v1')).cabinet""")
    assert len(before) == 4
    page.evaluate("""() => {
        const key='bell-house.ninth.v1', save=JSON.parse(localStorage.getItem(key));
        save.active.route=['stale'];
        save.cabinet.splice(2, 0, {route:['bad'], choice:'hold'});
        localStorage.setItem(key, JSON.stringify(save));
    }""")
    page.reload()
    assert "Sealed readings recovered: 4" in page.locator(".storage").inner_text()
    action(page, "send-may").click()
    page.reload()
    page.locator("#shelf").click()
    assert page.locator('[data-action^="past-"]').count() == 4
    after = page.evaluate("""() => JSON.parse(localStorage.getItem('bell-house.ninth.v1')).cabinet""")
    assert before == after
    action(page, "past-3").click()
    assert "A space in the register" in page.locator("#drawer-body").inner_text()
    mobile = browser.new_context(viewport={"width":390,"height":844}, is_mobile=True,
                               has_touch=True, device_scale_factor=1)
    phone=mobile.new_page()
    phone.on("pageerror",lambda error:errors.append(str(error)))
    phone.goto(url)
    assert phone.evaluate("document.documentElement.scrollWidth === innerWidth")
    phone.screenshot(path=options.output/"mobile.png", full_page=True)
    phone.locator(".skipaction").tap()
    action(phone,"send-may").tap()
    phone.reload()
    assert "May Finch" in phone.locator("#leaf h2").inner_text()
    phone.screenshot(path=options.output/"mobile-reply.png", full_page=True)
    assert not errors, errors
    print(json.dumps({"browser":browser.version,"desktop":[1360,900],"mobile":[390,844],
                      "protocol":"loopback HTTP","keyboard":True,"touch":True,"fridayOpeningDateChecked":True,"drawerReread":True,
                      "reloadReply":True,"cabinetReopened":3,"branchPrefixRetained":2,"changedSingleAddress":True,"pausedResume":True,"custodyByWitness":True,"recoveredIntactSealedFiles":4,"readEndings":endings,
                      "pageErrors":errors},indent=2))
