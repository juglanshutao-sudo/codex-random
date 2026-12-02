"""Browser acceptance. Run from project root: python tests/browser.py"""
from pathlib import Path
import json, tempfile
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args): pass
server=ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=str(ROOT)))
Thread(target=server.serve_forever,daemon=True).start()
URL=f"http://127.0.0.1:{server.server_port}/index.html"
with tempfile.TemporaryDirectory(prefix="catchword-play-") as temp, sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path="/usr/bin/chromium",args=["--no-sandbox","--disable-dev-shm-usage"])
    ctx=browser.new_context(viewport={"width":1440,"height":1000},accept_downloads=True)
    page=ctx.new_page()
    errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
    page.goto(URL)
    def keyboard_activate(selector):
        # Reach each control using only Tab, then activate it with Space.
        for _ in range(120):
            if page.evaluate("s=>document.activeElement.matches(s)",selector):
                page.keyboard.press("Space");return
            page.keyboard.press("Tab")
        raise AssertionError("unreachable control "+selector)
    def button(name):return page.get_by_role("button",name=name,exact=True)
    assert page.locator("#title").text_content()=="The Bell Without a Tongue"
    page.screenshot(path=str(ROOT/"evidence/desktop.png"))
    keyboard_activate("#test")
    assert "conflict" in page.locator("#message").text_content()
    keyboard_activate("#turn");assert "Inside" in page.locator("#face-state").text_content()
    keyboard_activate(".slot[data-sheet='0']")
    keyboard_activate("#outward")
    keyboard_activate("#reverse")
    before=page.locator("#order").text_content()
    page.reload()
    assert page.locator("#order").text_content()==before and "Inside" in page.locator("#face-state").text_content()
    keyboard_activate(".slot[data-sheet='1']");keyboard_activate("#reverse")
    keyboard_activate(".slot[data-sheet='2']");keyboard_activate("#reverse")
    keyboard_activate("#test");assert "agree" in page.locator("#message").text_content()
    keyboard_activate("input[name='witness'][value='0']");keyboard_activate("#file")
    assert "opposite" in page.locator("#message").text_content()
    # Native radio groups use arrow keys to reach the second choice.
    for _ in range(120):
        if page.evaluate("document.activeElement.matches('input[name=witness]')"):break
        page.keyboard.press("Tab")
    page.keyboard.press("ArrowDown")
    keyboard_activate("input[type='checkbox'][value='1']");keyboard_activate("input[type='checkbox'][value='2']")
    keyboard_activate("#file");assert "still permit" in page.locator("#message").text_content()
    before_compare=page.locator("#order").text_content()
    keyboard_activate("#compare")
    compare=page.get_by_role("dialog",name="Two readings of the papers",exact=True)
    assert compare.is_visible()
    assert "1 compatible binding." in compare.text_content() and "3 compatible bindings." in compare.text_content()
    keyboard_activate(".alternative details summary")
    assert "leaf " in compare.locator("details[open]").text_content()
    assert "Still at odds" in compare.locator("details[open]").text_content()
    page.screenshot(path=str(ROOT/"evidence/comparison.png"))
    page.keyboard.press("Escape")
    assert before_compare==page.locator("#order").text_content()
    keyboard_activate("input[type='checkbox'][value='1']");keyboard_activate("input[type='checkbox'][value='0']")
    keyboard_activate("#file");assert "Nan Ellis" in page.locator("#resolution").text_content()
    page.screenshot(path=str(ROOT/"evidence/filed.png"),full_page=True)
    print("Desktop keyboard-only: wrong folds, reversed faces, partial reload, valid folds, rejected witness, insufficient citations, successful Nan Ellis filing.")
    page.select_option("#dossier","blue");assert "Blue" in page.locator("#title").text_content()
    page.select_option("#dossier","bell");page.reload()
    assert "Nan Ellis" in page.locator("#resolution").text_content()
    button("Field guide").click()
    assert page.get_by_role("dialog",name="Working with a gathering",exact=True).is_visible()
    page.keyboard.press("Escape")
    button("Casebook").click()
    assert page.get_by_role("dialog",name="Your casebook",exact=True).is_visible()
    with page.expect_download() as down:button("Export casebook").click()
    archive=Path(temp)/"book.json";down.value.save_as(archive)
    bad=Path(temp)/"bad.json";bad.write_text('{"version":1}')
    page.locator("#import-file").set_input_files(bad)
    page.get_by_text("This file could not be verified.",exact=False).wait_for()
    assert json.loads(archive.read_text())["entries"]["bell"]["filed"]
    other=browser.new_context(viewport={"width":390,"height":844},is_mobile=True,has_touch=True)
    phone=other.new_page();phone.goto(URL);phone.select_option("#dossier","blue")
    phone.get_by_role("button",name="Keel outer · β first").tap()
    phone.locator("#turn").tap()
    assert "Inside" in phone.locator("#face-state").text_content()
    phone.evaluate("window.scrollTo({top:0,behavior:'instant'})")
    assert phone.evaluate("document.documentElement.scrollWidth <= innerWidth")
    phone.screenshot(path=str(ROOT/"evidence/mobile.png"),full_page=True)
    phone.get_by_role("button",name="Casebook",exact=True).tap()
    phone.locator("#import-file").set_input_files(archive)
    phone.get_by_text("Casebook opened.",exact=True).wait_for()
    assert phone.get_by_role("dialog",name="Your casebook",exact=True).is_visible()
    phone.get_by_role("button",name="Return to table").tap()
    assert "Nan Ellis" in phone.locator("#resolution").text_content()
    blocked=browser.new_context();blocked.add_init_script("Storage.prototype.setItem=function(){throw Error('unavailable')}")
    nop=blocked.new_page();nop.goto(URL);nop.locator("#turn").click()
    assert "export" in nop.locator("#save-status").text_content()
    assert not errors, errors
    print("Cross-dossier reopen, rejected damaged JSON, portable export, import into independent mobile context, 390px width/touch turn, blocked browser storage fallback: passed.")
    browser.close()
