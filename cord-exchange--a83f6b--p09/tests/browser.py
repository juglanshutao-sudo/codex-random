"""Run with Python Playwright and Chromium. Proves full shifts via the rendered controls."""
import json
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parents[1]
TRACE = json.loads((ROOT / "evidence/v0-traces.json").read_text())["perfect"]
URL = "http://127.0.0.1:39109/"

def operate(page, shift, tap=False, actions=None):
    page.locator("#shift").select_option(str(shift))
    def press(loc):
        loc.tap() if tap else loc.click()
    completed, results = 0, []
    for a in (actions or TRACE[shift]["actions"]):
        model = page.evaluate("state")
        c = model["calls"][a["call"]] if "call" in a else None
        if a["type"] == "answer":
            press(page.locator(f'[data-port="{c["from"]}"]'))
        elif a["type"] == "patch":
            press(page.locator(f'[data-pair="{c["circuit"]}"]'))
            press(page.locator(f'[data-port="{a["port"]}"]'))
        elif a["type"] in ("ring","clear"):
            press(page.locator(f'[data-pair="{c["circuit"]}"]'))
            press(page.locator("#compactAction" if tap else "#primary"))
        else:
            if page.locator("#primary").inner_text()=="Wait one beat":
                press(page.locator("#compactAction" if tap else "#primary"))
            else:
                press(page.locator("#defer"))
        completed += 1
        assert int(page.locator("#beat").inner_text()) == completed, (completed,a,page.locator("#detail").inner_text())
        if completed==2:
            if shift<2:
                page.screenshot(path=str(ROOT / "evidence" / ("phone.png" if tap else "desktop.png")),full_page=True)
            page.reload()
            assert int(page.locator("#beat").inner_text()) == completed
        results.append(page.locator("#cue").inner_text())
    assert page.locator("#cue").inner_text()=="Shift complete"
    peak = page.locator("#score").inner_text()
    press(page.locator("#history")); press(page.locator("#prev"))
    assert f"Beat {completed-1:02}" in page.locator("#playStatus").inner_text()
    page.locator("#scrub").fill("0")
    assert "Beat 00" in page.locator("#playStatus").inner_text()
    if shift==2:
        page.locator("#scrub").fill("1")
        assert "Answer Station" in page.locator("#benchAction").inner_text()
        if tap:
            assert "Answer Post Office" in page.locator("#playAction").inner_text()
            assert "1 callback." in page.locator("#benchTotals").inner_text()
            assert "First timeout at beat 3" in page.locator("#benchResult").inner_text()
            page.screenshot(path=str(ROOT/"evidence"/"dispatch-comparison.png"))
        else:
            assert "Answer Station" in page.locator("#playAction").inner_text()
            assert "0 callbacks" in page.locator("#benchTotals").inner_text()
    press(page.locator("#close"))
    assert int(page.locator("#beat").inner_text())==completed
    return {"shift":shift,"beats":completed,"served":peak,"input":"touch" if tap else "pointer","reloaded_at":2}

def main():
    server=ThreadingHTTPServer(("127.0.0.1",39109),partial(SimpleHTTPRequestHandler,directory=str(ROOT)))
    Thread(target=server.serve_forever,daemon=True).start()
    report=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path="/usr/bin/chromium",args=["--no-sandbox"])
        for shift,width,height,tap in [(0,1280,850,False),(1,390,844,True)]:
            context=browser.new_context(viewport={"width":width,"height":height},has_touch=tap,is_mobile=tap,device_scale_factor=1)
            page=context.new_page();errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
            page.goto(URL)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            if not tap:
                page.locator('[data-port="0"]').focus();page.keyboard.press("Enter")
                assert "Hotel" in page.locator("#cue").inner_text()
                page.locator('[data-port="1"]').click()
                assert "Wrong subscriber" in page.locator("#detail").inner_text()
                assert int(page.locator("#beat").inner_text())==1
                page.locator("#restart").click();page.locator("#confirm").click()
            if tap:
                page.locator("#shift").select_option("1")
                for _ in range(14): page.locator("#compactAction").tap()
                page.locator('[data-port="2"]').tap()
                assert "Printworks" in page.locator("#cue").inner_text()
                page.locator('[data-port="5"]').tap()
                assert int(page.locator("#beat").inner_text())==16
                assert page.locator('[data-pair="1"] small').inner_text()=="On hold"
                assert page.locator('[data-pair="0"] small').inner_text()=="On hold"
                page.locator('[data-pair="0"]').tap()
                page.locator('[data-port="5"]').tap()
                assert "is busy" in page.locator("#detail").inner_text()
                assert int(page.locator("#beat").inner_text())==16
                report.append({"regression":"answer calling destination into Pair B; preserve busy-line refusal","beat":16})
                page.locator("#restart").tap();page.locator("#confirm").tap()
            report.append(operate(page,shift,tap))
            page.locator("#shift").select_option(str(1-shift))
            assert int(page.locator("#beat").inner_text())==0
            page.locator("#shift").select_option(str(shift))
            assert page.locator("#cue").inner_text()=="Shift complete"
            bench=json.loads((ROOT/"evidence/v3-dispatch.json").read_text())
            report.append(operate(page,2,tap,bench["postOfficeFirst" if tap else "stationFirst"]["actions"]))
            # A two-shift V1 save must still restore progress and gain an empty third desk.
            page.evaluate("""() => {const k='briarwick.cord-exchange.v1';const d=JSON.parse(localStorage.getItem(k));d.sessions.length=2;d.shift=0;localStorage.setItem(k,JSON.stringify(d));}""")
            page.reload();page.locator("#shift").select_option(str(shift))
            assert page.locator("#cue").inner_text()=="Shift complete"
            page.locator("#shift").select_option("2");assert page.locator("#beat").inner_text()=="00"
            page.evaluate("localStorage.setItem('briarwick.cord-exchange.v1','bad')")
            page.reload();assert int(page.locator("#beat").inner_text())==0
            assert "Unreadable" in page.locator("#saved").inner_text()
            assert not errors,errors
            context.close()
        browser.close()
    server.shutdown();server.server_close()
    print(json.dumps(report,indent=2))

if __name__ == "__main__": main()
