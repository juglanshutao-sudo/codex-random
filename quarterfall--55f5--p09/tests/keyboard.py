"""Regression checks for the reviewer's keyboard and accessible name findings."""
import functools
import json
import os
import sys
import threading
from http.server import ThreadingHTTPServer
from playwright.sync_api import sync_playwright
sys.dont_write_bytecode = True
from browser import QuietHandler, ROOT, EVIDENCE


def run():
    server = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(QuietHandler, directory=ROOT))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path=os.environ.get("CHROMIUM", "/usr/bin/chromium"),args=["--no-sandbox"])
            page = browser.new_page(reduced_motion="reduce")
            page.goto(f"http://127.0.0.1:{server.server_port}")
            page.locator("#setup").click()
            page.locator("#mode").select_option("local")
            page.locator("#newForm button").click()
            assert page.evaluate("document.activeElement.id")=="setup"
            page.keyboard.press("3")
            page.wait_for_function("document.querySelector('#turn').textContent==='TURN 02'",timeout=1200)
            page.get_by_role("button",name="Rules",exact=True).click()
            assert page.get_by_role("dialog",name="How to play").is_visible()
            page.keyboard.press("Escape")
            assert page.evaluate("document.activeElement.id")=="rules"
            page.keyboard.press("4")
            page.wait_for_function("document.querySelector('#turn').textContent==='TURN 03'",timeout=1200)
            page.locator("button.lane[data-lane='2']").focus()
            page.keyboard.press("Enter")
            page.wait_for_function("document.querySelector('#turn').textContent==='TURN 04'",timeout=1200)
            assert page.evaluate("document.activeElement.matches('.lane:enabled')")
            page.locator("#shelf").click()
            page.locator("#loadCode").focus()
            page.keyboard.type("123")
            assert page.locator("#loadCode").input_value()=="123"
            page.keyboard.press("Escape")
            assert page.locator("#turn").inner_text()=="TURN 04"
            results={"setup_shortcut":True,"rules_shortcut":True,"enter_restores_lane":True,"dialog_accessible_name":"How to play","typing_insulated":True}
            (EVIDENCE/"keyboard.json").write_text(json.dumps(results,indent=2)+"\n")
            print(results)
            browser.close()
    finally:
        server.shutdown()


if __name__=="__main__":
    run()
