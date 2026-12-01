"""Exercise a direct file URL, edit, record, reopen and compare actual downloaded frames."""
from pathlib import Path
import hashlib
import json
import os
import shutil
import tempfile
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from PIL import Image
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
out = Path(os.environ.get("RIPPLE_EVIDENCE", root / "evidence"))
out.mkdir(exist_ok=True, parents=True)
class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=root))
Thread(target=server.serve_forever, daemon=True).start()
entry = f"http://127.0.0.1:{server.server_port}/index.html"
with sync_playwright() as pw, tempfile.TemporaryDirectory() as tmp:
    chrome = os.environ.get("CHROMIUM") or shutil.which("chromium")
    browser = pw.chromium.launch(executable_path=chrome, args=["--no-sandbox"])
    page = browser.new_page(viewport={"width": 1366, "height": 910}, device_scale_factor=1,
                            accept_downloads=True, reduced_motion="reduce")
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(entry)
    assert page.locator("#state-label").inner_text() == "Still frame"
    assert page.locator("#time-out").inner_text() == "2.40 s"
    page.screenshot(path=out / "desktop.png", full_page=True)
    def save(selector, target):
        with page.expect_download() as pending:
            page.locator(selector).click()
        pending.value.save_as(target)
    save("#export",out / "estuary.png")
    art = page.locator("#art")
    art.focus()
    art.press("ArrowRight")
    art.press("Enter")
    assert page.locator("#count").inner_text() == "4 / 8"
    page.locator("#show").check()
    assert page.locator(".marker").count() == 4
    page.locator("#angle").focus()
    page.keyboard.press("ArrowLeft")
    assert page.locator("#angle-out").inner_text() == "17°"
    page.get_by_role("button",name="Cyanotype").click()
    page.locator("#seed").fill("811")
    page.locator("#seed").press("Tab")
    page.locator("#play").click()
    page.wait_for_function("document.querySelector('#time-out').textContent !== '2.40 s'")
    page.locator("#play").click()
    stopped = page.locator("#time-out").inner_text()
    page.wait_for_timeout(350)
    assert page.locator("#time-out").inner_text() == stopped
    page.locator("#time").fill("13.5")
    save("#save",out/"blue-study.json")
    recipe = json.loads((out/"blue-study.json").read_text())
    assert (recipe["seed"],recipe["angle"],recipe["time"],len(recipe["sources"]))==(811,17,13.5,4)
    save("#export",out/"blue-study.png")
    page.reload()
    page.locator("#file").set_input_files(out/"blue-study.json")
    page.wait_for_function("document.querySelector('#message').textContent.startsWith('Recipe opened')")
    save("#export",Path(tmp)/"again.png")
    assert (Path(tmp)/"again.png").read_bytes()==(out/"blue-study.png").read_bytes()
    bad = Path(tmp)/"bad.json"
    bad.write_text(json.dumps({**recipe,"palette":["Ember"]}))
    page.locator("#file").set_input_files(bad)
    page.wait_for_function("document.querySelector('#message').textContent.startsWith('Could not open')")
    assert page.locator("#seed").input_value()=="811"
    assert page.get_by_role("button",name="Cyanotype").get_attribute("aria-pressed")=="true"
    save("#export",Path(tmp)/"after-invalid.png")
    assert (Path(tmp)/"after-invalid.png").read_bytes()==(out/"blue-study.png").read_bytes()
    legacy_path=Path(tmp)/"old-version.json"
    legacy_path.write_text(json.dumps({**recipe,"format":"ripple-lantern/1"}))
    page.locator("#file").set_input_files(legacy_path)
    page.wait_for_function("document.querySelector('#message').textContent.startsWith('Recipe opened')")
    save("#export",Path(tmp)/"legacy.png")
    legacy_hash=hashlib.sha256(Image.open(Path(tmp)/"legacy.png").convert("RGBA").tobytes()).hexdigest()
    assert legacy_hash=="b8348b758a698168109d57698b9d9c7e811e7c60b997ec87347ac034674449f1",legacy_hash
    mobile = browser.new_page(viewport={"width":390,"height":844},is_mobile=True,has_touch=True,
                              device_scale_factor=1,reduced_motion="reduce")
    mobile.goto(entry)
    mobile.locator("#art").tap(position={"x": 170,"y":95})
    assert mobile.locator("#count").inner_text()=="4 / 8"
    mobile.locator("#show").check()
    mobile.screenshot(path=out/"mobile.png",full_page=True)
    assert mobile.evaluate("document.documentElement.scrollWidth <= innerWidth")
    action_heights=[mobile.locator("#"+action).bounding_box()["height"] for action in ("open","save","export")]
    assert min(action_heights)>=44
    assert Image.open(out/"estuary.png").size==(720,480)
    assert not errors, errors
    print(json.dumps(dict(browser=browser.version,entry="localhost /index.html",desktop=[1366,910],mobile=[390,844],
                          png=[720,480],legacy_rgba_sha256=legacy_hash,mobile_file_button_heights=action_heights,recipe=recipe,reopened_png_byte_equal=True,
                          png_sha256=hashlib.sha256((out/"blue-study.png").read_bytes()).hexdigest(),
                          keyboard_placement=True,touch_placement=True,paused_by_default=True,
                          pause_verified=True,invalid_palette_array_preserved_png_and_selection=True,page_errors=errors),indent=2))
    browser.close()
