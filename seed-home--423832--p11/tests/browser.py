"""Run the campaign in local Chromium. Pass a screenshot prefix to capture the desktop and compact boards."""
import sys
import functools
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass
server=ThreadingHTTPServer(("127.0.0.1",0),functools.partial(Quiet,directory=root))
threading.Thread(target=server.serve_forever,daemon=True).start()
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path="/usr/bin/chromium",args=["--no-sandbox"])
    page=browser.new_page(viewport={"width":1220,"height":850},reduced_motion="reduce")
    errors=[]
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto("http://127.0.0.1:"+str(server.server_port)+"/")
    page.get_by_role("button",name="Pit C, 2 seeds").click()
    assert page.locator("#status").inner_text()=="Landed in Home"
    if len(sys.argv)>1:
        page.screenshot(path=str(root/"evidence"/(sys.argv[1]+"-desktop.png")))
        page.set_viewport_size({"width":390,"height":844})
        page.screenshot(path=str(root/"evidence"/(sys.argv[1]+"-mobile.png")))
    for pit in "DCDBD": page.keyboard.press(pit.lower())
    assert page.locator("#status").inner_text()=="Harvest complete"
    page.get_by_role("button",name="Move log").click()
    page.get_by_role("button",name="Opening board").click()
    page.keyboard.press("a")
    assert "Stranded" in page.locator("#status").inner_text()
    if len(sys.argv)>1:
        page.screenshot(path=str(root/"evidence"/(sys.argv[1]+"-stranded-mobile.png")))
    page.reload()
    assert "Stranded" in page.locator("#status").inner_text()
    page.get_by_role("button",name="Move log").click()
    assert page.get_by_role("button",name="Harvest",exact=False).count()==1
    page.get_by_role("button",name="Replay this sow").click()
    assert page.get_by_role("heading",name="Sow trace").is_visible()
    assert page.locator(".trace-list li").count()==2
    assert page.locator(".trace-list li div").all_inner_texts()==["B → C","D → Home → A"]
    assert "empty pit" in page.locator("#dialog-body").inner_text()
    page.get_by_role("button",name="Close dialog").click()
    page.get_by_role("button",name="Campaign",exact=False).click()
    page.get_by_role("button",name="Silent plot",exact=False).click()
    page.get_by_role("button",name="Declare opening impossible").click()
    assert page.get_by_role("heading",name="Closed field").is_visible()
    assert not errors,errors
    print("PASS Chromium: sow C, win six-turn classic, reopen branch, retain harvest, diagnose closed plot")
    browser.close()
