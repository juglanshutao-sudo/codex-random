"""Exercise the distributed game through real keyboard/pointer controls and write evidence."""
import argparse
import json
from pathlib import Path
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from functools import partial
from threading import Thread
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument("--output", type=Path, default=ROOT/"evidence")
parser.add_argument("--chromium", default="chromium")
args = parser.parse_args()
args.output.mkdir(parents=True, exist_ok=True)
routes = json.loads((ROOT/"evidence/routes.json").read_text())
keys = dict(E="ArrowRight", N="ArrowUp", S="ArrowDown", W="ArrowLeft", H=" ")
class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass
server=ThreadingHTTPServer(("127.0.0.1",0),partial(QuietHandler,directory=ROOT))
Thread(target=server.serve_forever,daemon=True).start()
url=f"http://127.0.0.1:{server.server_port}/index.html"
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=__import__("shutil").which(args.chromium), args=["--no-sandbox"])
    desktop = browser.new_context(viewport={"width": 1340, "height": 900})
    page = desktop.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(url)
    page.screenshot(path=args.output/"desktop.png", full_page=True)
    page.keyboard.press("ArrowLeft")
    assert "unchanged" in page.locator("#feedback").inner_text()
    page.locator("#hint").click()
    assert "Row east" in page.locator("#feedback").inner_text()
    assert "B3, then drift to C3" in page.locator("#feedback").inner_text()
    assert page.locator("#chartSvg circle[stroke-dasharray]").count()==1
    for i,r in enumerate(routes):
        assert page.locator("#name").inner_text()==r["name"]
        for a in r["route"]:
            # Avoid Space activating a focused button. Check keyboard and the hold button.
            if a=="H": page.locator('[data-a="H"]').click()
            else: page.keyboard.press(keys[a])
        assert page.locator("#next").is_visible()
        assert page.locator("#best").inner_text()==str(r["par"])
        page.locator("#log").click()
        assert page.locator(".log-entry").count()==r["par"]
        assert page.locator("#replayBeat").inner_text().startswith(str(r["par"]))
        page.locator("#replayPrev").click()
        assert page.locator("#replayBeat").inner_text().startswith(str(r["par"]-1))
        page.locator("#replaySlider").focus()
        page.keyboard.press("Home")
        assert page.locator("#replayBeat").inner_text().startswith("1 /")
        if i==0:
            assert "Drift east to C3" in page.locator("#replayText").inner_text()
            page.screenshot(path=args.output/"replay.png",full_page=True)
        page.keyboard.press("Escape")
        assert page.locator("#turn").inner_text()==str(r["par"])
        if i==4: page.screenshot(path=args.output/"delivered.png", full_page=True)
        page.locator("#next").click()
    assert page.locator(".chart-list button").count()==6
    assert page.locator("#progress").inner_text()=="6 / 6"
    page.locator('[data-chart="0"]').click()
    page.keyboard.press("z")
    assert page.locator("#turn").inner_text()=="4"
    page.reload()
    assert page.locator("#turn").inner_text()=="4"
    page.locator("#restart").click()
    page.locator("#confirmRestart").click()
    assert page.locator("#turn").inner_text()=="0"
    assert page.locator("#best").inner_text()=="5"
    mobile=browser.new_context(viewport={"width":390,"height":844},is_mobile=True,has_touch=True,device_scale_factor=1)
    m=mobile.new_page()
    m.on("pageerror",lambda e: errors.append(str(e)))
    m.goto(url)
    m.screenshot(path=args.output/"mobile.png",full_page=True)
    assert m.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    # Tap B3 on the chart itself, then finish via the on-screen helm.
    b3=m.locator("#chartSvg").evaluate("""svg=>{const p=new DOMPoint(96,160).matrixTransform(svg.getScreenCTM()); return [p.x,p.y]}""")
    m.touchscreen.tap(*b3)
    assert m.locator("#position").inner_text()=="C3"
    for a in routes[0]["route"][1:]:
        m.locator(f'[data-a="{a}"]').tap()
    assert m.locator("#next").is_visible()
    m.locator("#next").tap()
    assert m.locator("#name").inner_text()=="Crosswind Cut"
    m.locator("#charts").tap()
    m.locator('[data-chart="2"]').tap()
    m.locator('[data-a="H"]').tap()
    assert "Ebb" in m.locator("#phase").inner_text()
    assert m.locator("#turn").inner_text()=="1"
    m.reload()
    assert m.locator("#turn").inner_text()=="1"
    assert m.locator("#name").inner_text()=="Latchwater"
    assert not errors, errors
    print(json.dumps({"chromium":browser.version,"desktop":[1340,900],"mobile":[390,844],
                      "desktop_campaign_wins":len(routes),"mobile_wins":1,
                      "undo_reload":True,"saved_best_after_restart":True,
                      "mobile_hold_reload":True,"map_tap":True,"visual_bearing":True,
                      "replay_scrub_all_six":True,"pageErrors":errors},indent=2))
    browser.close()
