from pathlib import Path
import json, os, threading, argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
args=argparse.ArgumentParser();args.add_argument("--stage",default="local");stage=args.parse_args().stage
out=ROOT/"evidence"
class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args): pass
server=ThreadingHTTPServer(("127.0.0.1",0),partial(QuietHandler,directory=str(ROOT)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f"http://127.0.0.1:{server.server_port}/index.html"
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.environ.get("CHROMIUM","/usr/bin/chromium"),headless=True,args=["--no-sandbox","--allow-file-access-from-files"])
    page=browser.new_page(viewport={"width":1440,"height":960},device_scale_factor=1)
    errors=[]; page.on("pageerror",lambda e:errors.append(str(e)))
    page.goto(url);page.evaluate("document.fonts.ready")
    assert page.locator("#commit").is_disabled()
    page.locator("#pin1").click(); page.locator("#step1p").click()
    page.locator("#step2p").click()
    page.reload();assert "05" in page.locator(".crew .number").inner_text()
    page.screenshot(path=out/f"{stage}-desktop.png",full_page=True)
    for i in range(6):
        page.locator("#balance").click()
        assert page.locator("#commit").is_enabled()
        if i==0:
            page.locator("#step3m").click();page.locator("#step1p").click()
        page.locator("#commit").click()
        if i==0:
            page.locator("#detail").click();assert page.locator(".replaytable tbody tr").count()==6
            before=page.evaluate("localStorage.getItem('salt-council.v1')")
            page.locator("#trial summary").click();page.locator("#trialFrom").select_option("3");page.locator("#trialTo").select_option("0")
            assert "4 → 1 票，少得 3 票" in page.locator("#trialResult").inner_text()
            assert page.evaluate("localStorage.getItem('salt-council.v1')")==before
            page.screenshot(path=out/f"{stage}-replay.png");page.locator("#close").click()
        if i<5:page.locator("#next").click()
    assert "赛季结算" in page.locator("#plantitle").inner_text()
    assert page.locator("#log .logrow").count()==6
    page.locator("#next").click()
    for _ in range(5):page.locator('dialog button:has-text("下一潮")').click()
    assert page.locator('dialog button:has-text("下一潮")').is_disabled()
    page.keyboard.press("Escape")
    page.locator("#bookButton").click()
    with page.expect_download() as evt:page.locator("#export").click()
    with open(evt.value.path(),encoding="utf-8") as f: snapshot=json.load(f)
    assert len(snapshot["moves"])==6 and snapshot["seed"]=="白鹭湾"
    page.locator("#file").set_input_files({"name":"bad.json","mimeType":"application/json","buffer":b"{}"})
    assert "原赛季" in page.locator("#modalFeedback").inner_text()
    page.locator("#file").set_input_files(ROOT/"samples/win.json")
    page.wait_for_selector("#dialog",state="hidden")
    assert "白鹭社胜出" in page.locator(".revealBody").inner_text()
    page.locator("#newButton").click();page.locator("#seed").fill("试潮");page.locator("#start").click()
    assert page.locator("#logCount").inner_text()=="0 / 6 潮已开"
    narrow=browser.new_page(viewport={"width":390,"height":844},device_scale_factor=1,is_mobile=True,has_touch=True)
    narrow.goto(url);narrow.evaluate("document.fonts.ready")
    narrow.locator("#pin0").tap();narrow.locator("#pin1").tap()
    assert narrow.locator(".crew .number").inner_text()=="06"
    assert narrow.evaluate("document.documentElement.scrollWidth===innerWidth")
    narrow.screenshot(path=out/f"{stage}-narrow.png",full_page=True)
    narrow.locator("#balance").tap();narrow.locator("#commit").tap();assert "开封结算" in narrow.locator("#plantitle").inner_text()
    compact=browser.new_page(viewport={"width":320,"height":700},device_scale_factor=1,is_mobile=True,has_touch=True)
    compact.goto(url);compact.locator("#balance").tap();compact.locator("#commit").tap();compact.locator("#detail").tap();compact.locator("#trial summary").tap()
    assert compact.locator("#trialResult").is_visible()
    assert compact.evaluate("document.documentElement.scrollWidth===innerWidth && document.querySelector('dialog').scrollWidth<=document.querySelector('dialog').clientWidth+1")
    assert not errors,errors
    print(json.dumps({"result":"PASS","browser":browser.version,"actions":["map and stepper","reload partial draft","six reveals","review 1..6","export","invalid import preserved","import win","new season","390px tap and settle","320px alternate move review","immutable counterfactual"],"errors":errors,"finalSave":snapshot},ensure_ascii=False,indent=2))
    browser.close()
server.shutdown()
