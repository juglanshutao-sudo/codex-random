"""Run the offline file entry in real Chromium. Use --capture to refresh visual evidence."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
import json
from pathlib import Path
import shutil
import sys
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
capture = "--capture" in sys.argv
evidence = ROOT/"evidence"
deals = json.loads((evidence/"probe.json").read_text())["deals"]
events = []
errors = []


def shot(page, name):
    if capture:
        page.screenshot(path=str(evidence/(name+".png")),full_page=True,animations="disabled")


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_args):
        pass


http = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=str(ROOT)))
Thread(target=http.serve_forever, daemon=True).start()
origin = f"http://127.0.0.1:{http.server_port}/"


def local_only(route):
    if route.request.url.startswith(origin):
        route.continue_()
    else:
        errors.append("External request: " + route.request.url)
        route.abort()


with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=shutil.which("chromium"),headless=True,args=["--no-sandbox"])
    desktop=browser.new_context(viewport={"width":1380,"height":875})
    desktop.route("**/*",local_only)
    page=desktop.new_page()
    page.on("pageerror",lambda err: errors.append(str(err)))
    page.goto(origin)
    assert page.locator("#target").text_content()=="18"
    shot(page,"desktop")
    for idx,n in enumerate(("5","7","9")):
        d=deals[n]
        assert page.locator("#score").text_content()=="00"
        if idx==1:
            page.keyboard.press("d")
            assert "Turns down E" in page.locator("#move-L").text_content()
            assert "Turns down C" in page.locator("#move-R").text_content()
        for j,(a,s,burn,gain) in enumerate(d["best"]["moves"]):
            page.keyboard.press(a.lower())
            assert page.locator("#tile-"+a).get_attribute("aria-pressed")=="true"
            if burn:
                assert "Turns down "+burn in page.locator("#move-"+s).inner_text()
            page.keyboard.press("ArrowLeft" if s=="L" else "ArrowRight")
            if idx==2 and j==0:
                page.reload()
                assert page.locator("#score").text_content()=="01"
        total=str(d["best"]["score"])
        assert page.locator("#score").inner_text()==total
        assert page.locator("#choice h3").text_content()=="Target reached"
        page.locator("#undo").click()
        assert int(page.locator("#score").inner_text())<int(total)
        page.locator("#redo").click()
        assert page.locator("#score").inner_text()==total
        page.locator("#review-hand").click()
        assert page.locator("#score").inner_text()=="00"
        for _ in d["best"]["moves"]:
            page.locator("#next-step").click()
        assert page.locator("#score").inner_text()==total
        page.locator("#back-step").click()
        assert int(page.locator("#score").inner_text())<int(total)
        page.locator("#leave-review").click()
        assert page.locator("#score").inner_text()==total
        if idx<2:page.locator("#advance").click()
        events.append({"chapter":idx+1,"keyboard_route":d["best"]["moves"],"terminal_score":int(total),"undo_redo":True,"stepped_replay":True})
    shot(page,"completed")
    page.locator("#desk").click()
    code=json.loads(page.locator("#replay-code").input_value())
    page.locator("#replay-code").fill(json.dumps({"version":1,"board":"opening","moves":[{"tile":"A","side":"R"},{"tile":"E","side":"L"}]}))
    page.locator("#load-replay").click()
    msg=page.locator("#import-error").inner_text()
    assert "Move 2: Tile E is burned." in msg
    page.locator("#replay-code").fill(json.dumps(code))
    page.locator("#load-replay").click()
    for _ in code["moves"]:page.locator("#next-step").click()
    assert page.locator("#score").inner_text()=="28"
    page.locator("#leave-review").click()
    page.locator("#restart").click()
    for a,s,_,_ in deals["9"]["greedy"]["moves"]:
        page.locator("#tile-"+a).click()
        page.locator("#move-"+s).click()
    assert page.locator("#choice h3").inner_text()=="Hand blocked"
    assert page.locator("#score").inner_text()=="19"
    mobile=browser.new_context(viewport={"width":390,"height":844},is_mobile=True,has_touch=True,device_scale_factor=1)
    mobile.route("**/*",local_only)
    phone=mobile.new_page()
    phone.on("pageerror",lambda err: errors.append(str(err)))
    phone.goto(origin)
    phone.locator("#ch-2").tap()
    phone.locator("#compare").tap()
    assert phone.locator(".branches tbody tr").count()==len({(row["moves"][0][0],row["moves"][0][1]) for row in deals["9"]["terminal_histories"]})
    assert ["E right","D","+1","28","0"] in [row.locator("th,td").all_text_contents() for row in phone.locator(".branches tbody tr").all()]
    shot(phone,"comparison")
    phone.locator("#close").tap()
    phone.locator("#tile-E").tap()
    assert phone.locator("#move-R").is_enabled()
    shot(phone,"mobile")
    phone.locator("#move-R").tap()
    assert phone.locator("#score").inner_text()=="01"
    phone.locator("#hint").tap()
    assert "Best reachable score: 28" in phone.locator("#notice").inner_text()
    phone.locator("#rules").tap()
    assert phone.locator("dialog").is_visible()
    phone.keyboard.press("Escape")
    assert not phone.locator("dialog").is_visible()
    assert phone.evaluate("document.documentElement.scrollWidth<=innerWidth")
    assert not errors,errors
    report={"browser":browser.version,"network":"only loopback permitted by test","desktop":[1380,875],"mobile":[390,844],"chapters":events,"forged_replay":msg,"replayed_import_score":28,"greedy_terminal_score":19,"mobile_touch_score":1,"uncaught_errors":errors}
    if capture:(evidence/"browser.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report))
    browser.close()
