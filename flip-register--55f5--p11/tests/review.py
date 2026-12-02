"""Reproduce the two independent review findings against the served editor."""
import json
import sys
sys.dont_write_bytecode = True
from browser import ROOT, Quiet, functools, threading, ThreadingHTTPServer, sync_playwright

def main():
    fixture = json.loads((ROOT/"examples/ember-study.flip.json").read_text())
    fixture["name"] = "Custom ink probe"
    fixture["palette"][1] = "#00ff00"
    fixture["palette"][2] = "#ffd281"
    failed = []
    def check(name, actual, expected):
        if actual != expected:
            failed.append(name)
        print(f"{'PASS' if actual == expected else 'FAIL'} {name}: {actual!r}")
    with ThreadingHTTPServer(("127.0.0.1",0),functools.partial(Quiet,directory=ROOT)) as server, sync_playwright() as w:
        threading.Thread(target=server.serve_forever,daemon=True).start()
        browser=w.chromium.launch(executable_path="/usr/bin/chromium",args=["--no-sandbox"])
        page=browser.new_page()
        page.goto(f"http://127.0.0.1:{server.server_port}")
        page.locator("#file").set_input_files(dict(name="custom.flip.json",mimeType="application/json",buffer=json.dumps(fixture).encode()))
        page.wait_for_function("document.querySelector('h1').textContent === 'Custom ink probe'")
        s=page.locator(".swatch").first;s.click()
        check("selected ink", page.locator("#ink-name").inner_text(), "Ink 01")
        check("selected RGB",page.locator("#hex").inner_text().upper(),"#00FF00")
        check("swatch accessible name",s.get_attribute("aria-label"),"Ink 01 · #00FF00")
        check("swatch tooltip",s.get_attribute("title"),"Ink 01 · #00FF00")
        check("relocated stock RGB",page.locator(".swatch").nth(1).get_attribute("aria-label"),"Honey ink")
        board=page.locator("#board");board.focus();board.press("Enter")
        check("keyboard cell label","Ink 01 · #00FF00" in board.get_attribute("aria-label"),True)
        page.locator("#new").click()
        check("replace dialog accessible name",page.get_by_role("dialog",name="Replace this clip?").count(),1)
        page.keyboard.press("Escape")
        check("Escape keeps current project",page.locator("h1").inner_text(),"Custom ink probe")
        browser.close();server.shutdown()
    if failed: raise SystemExit(f"{len(failed)} assertions failed")

if __name__ == "__main__": main()
