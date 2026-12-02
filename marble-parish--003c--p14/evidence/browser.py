"""Drive the real app, verify all five endings and capture the playable and print views."""
import argparse
import json
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument("--output", type=Path, required=True, help="folder for screenshots, PDF, and browser observations")
parser.add_argument("--chromium", default="/usr/bin/chromium")
args = parser.parse_args()
out = args.output.resolve()
out.mkdir(exist_ok=True, parents=True)

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args): pass

server = ThreadingHTTPServer(("127.0.0.1",0), partial(Quiet,directory=ROOT))
thread = threading.Thread(target=server.serve_forever,daemon=True)
thread.start()
url = "http://127.0.0.1:%s/" % server.server_port
observations = {}
with sync_playwright() as p:
    browser = p.chromium.launch(headless=True,executable_path=args.chromium,args=["--no-sandbox"])
    desktop=browser.new_context(viewport={"width":1280,"height":820},device_scale_factor=1)
    page=desktop.new_page()
    errors=[]
    page.on("pageerror",lambda e:errors.append(str(e)))
    page.goto(url)
    page.wait_for_selector(".socket-button")
    assert "01 / 05" in page.locator("#folio").inner_text()
    page.screenshot(path=out/"desktop.png",animations="disabled")
    page.pdf(path=out/"gatehouse-puzzle.pdf",prefer_css_page_size=True,print_background=True)
    def socket(label):
        return page.locator(f'.socket-button[aria-label^="{label},"]')
    # Reject an empty destination, focus and navigate to the known opening jump.
    socket("C3").click()
    assert "before" in page.locator("#notice").inner_text()
    socket("C1").focus()
    page.keyboard.press("Enter")
    page.keyboard.press("ArrowDown")
    page.keyboard.press("ArrowDown")
    page.keyboard.press("Enter")
    assert page.locator("#pegs").inner_text()=="6 marbles"
    page.reload()
    assert page.locator("#pegs").inner_text()=="6 marbles"
    assert page.locator("#history li").count()==1
    page.locator("#undo").click()
    assert page.locator("#pegs").inner_text()=="7 marbles"
    page.locator("#study").click()
    page.locator("#endpoint").select_option(label="B1")
    assert "Excluded by parity" in page.locator("#answer-box").inner_text()
    observations["parity_example"]=page.locator("#answer-box").inner_text()
    page.locator("#close").click()
    # Play every plate via ordinary controls with the solver's hint. A hint only selects.
    counts=[]
    for i in range(5):
        n=0
        while page.locator("#hint").is_enabled():
            page.locator("#hint").click()
            msg=page.locator("#notice").inner_text()
            landing=msg.split("Select ")[-1].split(" to play")[0]
            socket(landing).click()
            n+=1
            assert n<22
        assert page.locator("#pegs").inner_text()=="1 marble"
        assert page.locator("#progress").inner_text()==f"{i+1} / 5"
        counts.append(n)
        if i<4:page.locator("#next").click()
    observations["campaign_jumps"]=counts
    page.reload()
    assert page.locator("#progress").inner_text()=="5 / 5"
    page.get_by_role("button",name="Cloister Court, completed").click()
    page.locator("#restart").click()
    page.locator("#doReset").click()
    page.locator("#study").click()
    page.locator("#endpoint").select_option(label="B4")
    assert "Same class, no route" in page.locator("#answer-box").inner_text()
    observations["non_sufficiency"]=page.locator("#answer-box").inner_text()
    page.screenshot(path=out/"study.png",animations="disabled")
    page.locator("#close").click()
    page.locator("#custom").click()
    page.locator("#diagram").fill("oo")
    page.locator("#load").click()
    assert page.locator("#bad").inner_text()
    page.locator("#diagram").fill("oo*#\n#...")
    page.locator("#load").click()
    socket("A1").click()
    socket("C1").click()
    assert "Plate complete" in page.locator("#notice").inner_text()
    page.reload()
    assert page.locator("#title").inner_text()=="Imported board"
    assert page.locator("#pegs").inner_text()=="1 marble"
    observations["custom_reopen"]=True
    page.get_by_role("button",name="Orchard Steps, completed").click()
    page.locator("#restart").click()
    page.locator("#doReset").click()
    page.locator("#compare").click()
    assert page.locator(".branch-row").count()==5
    assert page.locator(".branch-verdict.winning").count()==3
    assert page.locator(".branch-verdict.losing").count()==2
    assert page.locator(".branch-summary").inner_text()=="One-marble finishes found: C2, C5."
    page.screenshot(path=out/"branches-desktop.png",animations="disabled")
    page.get_by_role("button",name="Play B3 → B5").click()
    assert page.locator("#history li").last.inner_text()=="B3 → B5"
    page.locator("#study").click()
    assert "Same class, no route" in page.locator("#answer-box").inner_text()
    page.locator("#close").click()
    page.locator("#undo").click()
    page.locator("#compare").click()
    page.get_by_role("button",name="Play B3 → D3").click()
    page.locator("#study").click()
    assert "Reachable in 7 jumps" in page.locator("#answer-box").inner_text()
    observations["played_classified_branches"]=["B3 → B5 losing","B3 → D3 winning"]
    page.locator("#close").click()
    page.locator("#custom").click()
    page.locator("#diagram").fill("#ooo#\noo.o@\nooooo\nooooo\noooo#")
    page.locator("#load").click()
    page.locator("#compare").click()
    assert "Search limit reached" in page.locator("#dialogBody").inner_text()
    assert page.locator(".branch-verdict.winning").count()==2
    assert page.locator(".branch-verdict.undetermined").count()==1
    observations["bounded_22_hole_import"]={"expanded":60000,"confirmed_winning":2,"undetermined":1}
    desktop.close()
    mobile=browser.new_context(viewport={"width":390,"height":844},device_scale_factor=1,is_mobile=True,has_touch=True)
    phone=mobile.new_page()
    phone.goto(url)
    phone.locator('.socket-button[aria-label^="C1,"]').tap()
    assert "land on" in phone.locator("#notice").inner_text()
    phone.screenshot(path=out/"mobile.png",animations="disabled")
    phone.locator('.socket-button[aria-label^="C3,"]').tap()
    assert phone.locator("#pegs").inner_text()=="6 marbles"
    assert phone.evaluate("document.documentElement.scrollWidth===innerWidth")
    observations["phone_touch"]=True
    phone.set_viewport_size({"width":320,"height":700})
    phone.locator("#custom").tap()
    phone.locator("#diagram").fill("o#*")
    phone.locator("#load").tap()
    assert phone.locator("#undo").is_disabled() and phone.locator("#restart").is_disabled()
    assert "at A1" in phone.locator("#notice").inner_text() and "requires C1" in phone.locator("#notice").inner_text()
    assert "Undo" not in phone.locator("#notice").inner_text()
    assert phone.evaluate("document.documentElement.scrollWidth===innerWidth")
    phone.locator("#editStalled").tap()
    assert phone.locator("#diagram").input_value()=="o#*"
    phone.locator("#diagram").fill("oo.*")
    phone.locator("#load").tap()
    phone.locator('.socket-button[aria-label^="A1,"]').tap()
    phone.locator('.socket-button[aria-label^="C1,"]').tap()
    assert "at C1" in phone.locator("#notice").inner_text() and "requires D1" in phone.locator("#notice").inner_text()
    assert phone.locator("#undo").is_enabled()
    phone.locator("#undo").tap()
    assert phone.locator("#pegs").inner_text()=="2 marbles"
    observations["dead_end_recovery_320px"]=True
    phone.get_by_role("button",name="Orchard Steps",exact=True).tap()
    phone.locator("#compare").tap()
    assert phone.locator(".branch-row").count()==5
    assert phone.locator("#dialog").evaluate("(d)=>d.scrollWidth===d.clientWidth")
    phone.screenshot(path=out/"branches-mobile.png",animations="disabled")
    phone.get_by_role("button",name="Play B3 → D3").tap()
    assert phone.locator("#history li").last.inner_text()=="B3 → D3"
    assert not errors,errors
    observations["chromium_version"]=browser.version
    observations["page_errors"]=errors
    browser.close()
server.shutdown()
print(json.dumps(observations,indent=2))
