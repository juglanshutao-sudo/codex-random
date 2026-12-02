"""Local end-to-end exercise. Playwright and a Chromium binary are test-only dependencies."""
import functools
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import shutil
import subprocess
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "evidence"
KEY = "parcel-divide-survey-v1"
class Silent(SimpleHTTPRequestHandler):
    def log_message(self, *args): pass
server = ThreadingHTTPServer(("127.0.0.1",0),functools.partial(Silent,directory=str(ROOT)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f"http://127.0.0.1:{server.server_port}/"
routes=json.loads(subprocess.check_output(["node",str(ROOT/"tests/routes.cjs")]))
observed=[]
def go(page, events):
    for e in events:
        if page.locator("#axis-v").count():
            page.locator("#axis-"+e["axis"]).click()
            while True:
                ix=page.locator(".roll span").inner_text().split()[1]
                line=ord(ix)-64 if e["axis"]=="v" else int(ix)
                if line==e["line"]: break
                page.locator("#next" if line<e["line"] else "#prev").click()
        else:
            page.locator("#pick-"+str(e["pick"])).click()
        page.locator("#commit").focus()
        page.keyboard.press("Enter")
def save_data(page):
    return page.evaluate("(k)=>JSON.parse(localStorage.getItem(k))",KEY)
with sync_playwright() as p:
    args={"executable_path":os.environ.get("CHROMIUM") or shutil.which("chromium"),"args":["--no-sandbox","--disable-dev-shm-usage"]}
    browser=p.chromium.launch(**args)
    errors=[]
    page=browser.new_page(viewport={"width":1280,"height":900},reduced_motion="reduce")
    page.on("pageerror",lambda err: errors.append(str(err)))
    page.goto(url)
    assert page.title().startswith("Parcel Divide")
    assert page.locator(".preview-label").inner_text()=="Your parcel values · Mill prices are private"
    page.screenshot(path=EVIDENCE/"desktop.png",full_page=True)
    page.locator("#rules").focus();page.keyboard.press("Enter")
    assert page.locator("dialog").is_visible()
    page.keyboard.press("Escape");assert page.locator("#rules").evaluate("el=>el===document.activeElement")
    page.locator("#axis-h").focus();page.keyboard.press("Space")
    assert page.locator("#axis-h").get_attribute("aria-pressed")=="true"
    page.reload();assert page.locator("#axis-h").get_attribute("aria-pressed")=="true"
    for i,route in enumerate(routes):
        if i:
            page.locator("#contracts").click();page.locator(f"[data-chapter='{i}']").click()
            assert page.locator("#name").inner_text()==route["name"]
        events=route["win"]["events"]
        go(page,events[:1])
        previous=save_data(page)
        page.reload()
        assert previous==save_data(page)
        if i==0:
            page.screenshot(path=EVIDENCE/"choose.png",full_page=True)
            page.locator("#inspect").click()
            assert page.locator("#alternate").count()==0
            assert "Revealed mill tariff" not in page.locator("body").inner_text()
            page.locator("#exitreplay").click()
        go(page,events[1:]); assert page.locator("#actiontitle").inner_text()=="Contract fulfilled"
        assert int(page.locator("#you").inner_text())==route["win"]["scores"][0]
        assert int(page.locator("#mill").inner_text())==route["win"]["scores"][1]
        page.locator("#review").click(); assert page.locator("#you").inner_text()=="0"
        before_study=save_data(page)
        assert page.locator("#alternate").is_visible()
        assert "Revealed mill tariff" in page.locator(".study").inner_text()
        if i==0:
            assert page.locator("#ceiling").inner_text()=="21 pts"
            page.locator("#alternate").select_option("0")
            assert page.locator("#ceiling").inner_text()=="11 pts"
            assert page.locator("#advantage").inner_text()=="10 pts below your recorded choice (21 pts)"
            assert "Studied boundary" in page.locator("#map-key").inner_text()
            page.screenshot(path=EVIDENCE/"study.png",full_page=True)
        for k,turn in enumerate(events):
            page.locator("#forward").click()
            if i==0 and k==0:
                page.locator("#alternate").select_option("1")
                assert page.locator("#ceiling").inner_text()=="18 pts"
                assert "3 pts below" in page.locator("#advantage").inner_text()
        assert page.locator(".study h3").inner_text()=="Closing account"
        assert save_data(page)==before_study
        assert page.locator("#you").inner_text()==str(route["win"]["scores"][0])
        assert page.locator("#forward").is_disabled()
        page.locator("#exitreplay").click()
        if i==0:
            page.screenshot(path=EVIDENCE/"settlement.png",full_page=True)
            page.locator("#retry").click();go(page,route["loss"]["events"])
            assert page.locator("#actiontitle").inner_text()=="Contract missed"
            assert save_data(page)["books"][0]["best"]==route["win"]["events"]
            page.locator("#review").click()
            page.locator("#alternate").select_option("1")
            assert page.locator("#advantage").inner_text()=="14 pts above your recorded choice (7 pts)"
            page.locator("#exitreplay").click()
        observed.append({"orchard":route["name"],"turns":len(events),"scores":route["win"]["scores"],"target":route["goal"]})
    data=save_data(page);data["books"][0]["events"]=[{"axis":"v","line":999,"pick":0}]
    page.evaluate("([k,d])=>localStorage.setItem(k,JSON.stringify(d))",[KEY,data]);page.reload()
    assert page.locator("#notice").is_visible() and page.locator("#name").inner_text()=="Quince Rise"
    page.locator("#contracts").click();page.locator("[data-chapter='0']").click()
    assert page.locator("#turn").inner_text().lower().startswith("turn 1")
    page.evaluate("(k)=>localStorage.setItem(k,'broken JSON')",KEY);page.reload()
    assert page.locator("#notice").is_visible() and page.locator("#commit").is_enabled()
    mobile=browser.new_page(viewport={"width":390,"height":844},is_mobile=True,has_touch=True,device_scale_factor=1,reduced_motion="reduce")
    mobile.goto(url)
    assert mobile.evaluate("document.documentElement.scrollWidth===innerWidth")
    assert mobile.locator(".preview-label").is_visible()
    jump_y=mobile.locator("#jump").bounding_box()["y"]
    commit_box=mobile.locator("#commit").bounding_box()
    assert jump_y<844
    assert commit_box["y"]+commit_box["height"]<=844,commit_box
    mobile.screenshot(path=EVIDENCE/"mobile.png",full_page=True)
    mobile.screenshot(path=EVIDENCE/"mobile-first-screen.png")
    mobile.locator("#jump").tap()
    assert mobile.locator("#axis-v").evaluate("el=>el===document.activeElement")
    mobile.evaluate("scrollTo(0,0)")
    mobile.locator(".tree").nth(0).tap();mobile.locator("#commit").tap()
    assert mobile.locator("#pick-0").is_visible()
    mobile.locator("#pick-1").tap();mobile.locator("#commit").tap()
    short=browser.new_page(viewport={"width":320,"height":568},is_mobile=True,has_touch=True,device_scale_factor=1,reduced_motion="reduce")
    short.goto(url)
    assert short.locator("#jump").bounding_box()["y"]<568
    assert short.evaluate("document.documentElement.scrollWidth===innerWidth")
    short.locator("#jump").tap()
    shortbox=short.locator("#commit").bounding_box()
    assert shortbox["y"]+shortbox["height"]<=568 and shortbox["y"]>=0
    assert short.locator("#axis-v").evaluate("el=>el===document.activeElement")
    short.screenshot(path=EVIDENCE/"compact-controls.png")
    short.locator("#commit").tap()
    assert short.locator("#actiontitle").inner_text()=="Pick your parcel"
    blocked=browser.new_page()
    blocked.add_init_script("Storage.prototype.setItem=function(){throw Error('storage disabled')}")
    blocked.goto(url);blocked.locator("#commit").click();assert "storage is unavailable" in blocked.locator("#notice").inner_text()
    assert not errors,errors
    result={"chromium":browser.version,"viewports":["1280x900","390x844","320x568"],"initialMobile":{"jumpY":jump_y,"commitBox":commit_box,"shortPhoneAfterJump":shortbox},"completed":observed,"browserErrors":errors,"verified":["keyboard controls and dialog focus return","draft and active turn preserved across reload","completed and failed contracts","entire replay returns settlement scores","best route retained on loss","damaged chapter isolation and malformed JSON","storage write failure still playable","mobile touch and overflow","both replay roles compare alternatives against independently enumerated ceilings","private tariffs withheld from live replay","study leaves saved route and score untouched","the first phone confirmation is visible on 390x844 and one jump away on 320x568"]}
    (EVIDENCE/"browser.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result,indent=2))
    browser.close()
server.shutdown()
