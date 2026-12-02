"""Run the campaign in local Chromium. Pass a screenshot prefix to capture the desktop and compact boards."""
import sys
import os
import json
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
    browser=pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH","/usr/bin/chromium"),args=["--no-sandbox"])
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
    page.get_by_role("button",name="Campaign",exact=True).click()
    page.get_by_role("button",name="Silent plot",exact=False).click()
    page.get_by_role("button",name="Declare opening impossible").click()
    assert page.get_by_role("heading",name="Closed field").is_visible()
    with page.expect_download() as proof_download:
        page.get_by_role("button",name="Download proof").click()
    assert json.loads(Path(proof_download.value.path()).read_text())["type"]=="closed"
    page.get_by_role("button",name="Close dialog").click()
    page.locator("#file").set_input_files(str(root/"evidence/demo-journal.json"))
    page.get_by_role("button",name="Import",exact=True).click()
    assert page.locator("#level-name").inner_text()=="Last light"
    page.get_by_role("button",name="Move log").click()
    page.get_by_role("button",name="Compare choices").click()
    assert page.locator(".compare tr").count()>2
    sole_win=page.locator(".compare tbody tr").evaluate_all("(rows)=>rows.filter(r=>r.cells[2].textContent!=='0').map(r=>r.cells[0].textContent)")
    assert sole_win==["↺ A"],sole_win
    page.get_by_role("button",name="Close dialog").click()
    page.get_by_role("button",name="Reverse next sow").click()
    assert "counterclockwise" in page.locator("#direction").inner_text().lower()
    if len(sys.argv)>1:
        page.set_viewport_size({"width":1220,"height":850})
        page.screenshot(path=str(root/"evidence"/(sys.argv[1]+"-turn-token.png")))
    for pit in "AADCD": page.keyboard.press(pit.lower())
    assert page.locator("#status").inner_text()=="Harvest complete"
    with page.expect_download() as exported:
        page.get_by_role("button",name="Export journal").click()
    saved=Path(exported.value.path()).read_bytes()
    assert json.loads(saved)["books"]["winter"]["cursor"]==9
    page.locator("#file").set_input_files({"name":"bad.json","mimeType":"application/json","buffer":b'{"version":1}'})
    page.get_by_role("heading",name="Journal could not be read").wait_for()
    page.get_by_role("button",name="Close dialog").click()
    assert page.locator("#status").inner_text()=="Harvest complete"
    fresh=browser.new_context(viewport={"width":320,"height":720},has_touch=True)
    touch=fresh.new_page();touch.on("pageerror",lambda error: errors.append(str(error)))
    touch.goto(page.url)
    touch.locator("#file").set_input_files({"name":"journal.json","mimeType":"application/json","buffer":saved})
    touch.get_by_role("button",name="Import",exact=True).tap()
    assert touch.locator("#status").inner_text()=="Harvest complete"
    assert touch.evaluate("document.documentElement.scrollWidth <= innerWidth")
    touch.get_by_role("button",name="Campaign",exact=True).tap()
    touch.get_by_role("button",name="Five furrows",exact=False).tap()
    touch.get_by_role("button",name="Pit E, 1 seed").tap()
    assert touch.locator("#status").inner_text() in ("Lifting seeds","Sowing seeds","Landed in Home")
    if touch.get_by_role("button",name="Finish sow").count():
        touch.get_by_role("button",name="Finish sow").tap()
    assert touch.locator("#status").inner_text()=="Landed in Home"
    assert not errors,errors
    print("PASS Chromium desktop and 320/390px compact. Classic harvest, failed sibling and reload, reduced-motion trace, diagnostic proof download, branch comparison, reverse-token harvest, untouched state after invalid import, journal transfer to fresh touch context, normal-motion play and skip.")
    browser.close()
