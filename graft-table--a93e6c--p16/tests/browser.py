"""Drive real controls on desktop and a touch viewport. Run from project root."""
import json
import os
import threading
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
evidence = root / "evidence" / "v3"
log = {"viewports": [], "moves": [], "assertions": []}

def status(page):
    return [page.locator(s).inner_text() for s in ("#season","#sap","#score","#seed","#breakdown")]

class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

local = ThreadingHTTPServer(("127.0.0.1",0),partial(QuietHandler,directory=str(root)))
threading.Thread(target=local.serve_forever,daemon=True).start()
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM","/usr/bin/chromium"),
                                 args=["--no-sandbox","--disable-dev-shm-usage"])
    for width,height,touch in [(1360,900,False),(390,844,True)]:
        ctx = browser.new_context(viewport={"width":width,"height":height},has_touch=touch,
                                  reduced_motion="reduce",locale="zh-CN")
        page = ctx.new_page()
        activate = lambda loc: loc.tap() if touch else loc.click()
        errors = []
        page.on("pageerror",lambda e:errors.append(str(e)))
        page.on("dialog",lambda dialog: dialog.accept())
        page.goto(f"http://127.0.0.1:{local.server_port}/index.html")
        page.locator("#rules").click()
        assert page.locator("#manual").is_visible()
        page.keyboard.press("Escape")
        assert not page.locator("#manual").is_visible()
        # Try a southward extension, then turn back toward the center.
        # A blocked preferred square falls back to a visible legal alternative.
        # Cells are A1..E5 in row order, seed 1601.
        moves = [
            (4,0,17), (3,1,18), (4,2,13), (2,2,14),
            (3,0,19), (2,0,16), (4,1,11), (1,2,6),
            (2,0,21), (3,0,7), (4,2,2), (6,3,3)
        ]
        for step,(face,rot,pos) in enumerate(moves,1):
            if step in (1,4,7,10):
                pick=1 if step in (1,7) else 0
                activate(page.locator(f'[data-contract="{pick}"]'))
            activate(page.locator(f'.die[data-face="{face}"]'))
            for _ in range(rot):
                page.locator("#rotate").click()
            tile=page.locator(f'.cell[data-pos="{pos}"]')
            if not tile.is_enabled():
                # Select an alternate visible placement of the drafted die.
                for _ in range(4):
                    if page.locator(".cell.legal").count(): break
                    page.locator("#rotate").click()
                alternatives=page.locator(".cell.legal")
                if alternatives.count(): tile=alternatives.first
                else: tile=page.locator("#rest")
            element=tile.get_attribute("data-pos")
            activate(tile)
            page.wait_for_function("n=>JSON.parse(localStorage.getItem('orchard.graft-table.v3'))?.log.length===n",arg=step)
            if not touch: log["moves"].append({"step":step,"die":face,"actual_cell":element})
            if step==9:
                before=status(page)
                page.reload()
                page.wait_for_function("document.documentElement.dataset.ready==='true'")
                assert before==status(page)
                for f in page.locator(".die").all():
                    activate(f)
                    for _ in range(4):
                        if page.locator(".cell.legal").count(): break
                        activate(page.locator("#rotate"))
                    if page.locator(".cell.legal").count(): break
                assert page.locator(".cell.legal").count()
                page.locator('h1').click()
                page.evaluate("window.scrollTo(0,0)")
                assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
                page.screenshot(path=str(evidence/("mobile.png" if touch else "desktop.png")),full_page=True)
        assert page.locator("#end").is_visible()
        assert page.locator(".picking").is_hidden()
        end=status(page)
        actual=page.evaluate("JSON.parse(localStorage.getItem('orchard.graft-table.v3'))")
        del actual["revision"]
        assert len(actual["log"])==12
        if not touch:
            log["replay"]=actual
        else:
            assert log["replay"]==actual
        page.reload()
        page.wait_for_function("document.documentElement.dataset.ready==='true'")
        assert status(page)==end
        if not touch:
            page.screenshot(path=str(evidence/"harvest.png"),full_page=True)
        page.locator("#review").click()
        page.locator("#scrub").focus()
        page.keyboard.press("Home")
        assert page.locator("#score").inner_text()=="0"
        assert page.locator(".occupied").count()==1
        assert "0 / 12" in page.locator("#cursor").inner_text()
        page.keyboard.press("ArrowRight")
        assert page.locator(".occupied").count()==2
        page.keyboard.press("End")
        assert page.locator("#score").inner_text()==end[2]
        page.locator("#resume").click()
        assert status(page)==end
        page.locator("#restart").click()
        page.wait_for_function("document.getElementById('score').textContent==='0'")
        assert page.locator("#seed").inner_text()==end[3]
        page.locator("#new").click()
        page.wait_for_function("prior=>document.getElementById('seed').textContent!==prior",arg=end[3])
        assert not errors,errors
        log["viewports"].append({"width":width,"height":height,"touch":touch,"end":end,"errors":errors})
        ctx.close()
    browser.close()
local.shutdown()
log["assertions"]=["manual + Escape","real button input through 12 hands","middle restore","finished restore",
                    "no horizontal overflow","replay endpoints and intermediate frame","same and new seed restart"]
print(json.dumps(log,ensure_ascii=False,indent=2))
