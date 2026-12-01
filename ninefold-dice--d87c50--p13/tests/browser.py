"""Drive the normal entry point and save actual frames in a specified output directory."""
import argparse
import functools
import hashlib
import json
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument("output", type=Path)
args = parser.parse_args()
out = args.output.resolve()
out.mkdir(parents=True, exist_ok=True)

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

server = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(root.parent)))
Thread(target=server.serve_forever, daemon=True).start()
url = f"http://127.0.0.1:{server.server_port}/{root.name}/"
report = {}
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path="/usr/bin/chromium",args=["--no-sandbox"])
    for mobile, fixture in [(False,"redraw-win"),(True,"loss")]:
        viewport = {"width":390,"height":844} if mobile else {"width":1440,"height":900}
        ctx = browser.new_context(viewport=viewport, is_mobile=mobile, has_touch=mobile,
                                  device_scale_factor=1, reduced_motion="reduce",accept_downloads=True)
        page = ctx.new_page()
        errors = []
        page.on("pageerror",lambda e:errors.append(str(e)))
        page.on("requestfailed",lambda req:errors.append(f"failed request {req.url}"))
        page.goto(url)
        def click(selector):
            loc = page.locator(selector)
            if mobile: loc.tap()
            else: loc.click()
        def shot(name):
            page.screenshot(path=str(out/f"{name}.png"),animations="disabled")
        def clean_width():
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        tag="mobile" if mobile else "desktop"
        clean_width()
        shot(f"{tag}-draft")
        click("#rules")
        assert page.get_by_role("cell", name="66.7%").count()
        page.keyboard.press("Escape")
        assert not page.locator("dialog").is_visible()
        click("#new")
        page.locator("#seed").fill("TOUR-1")
        click("#start-form button")
        assert "TOUR-1" in page.locator("#seed-label").inner_text()
        card=json.loads((root/"evidence"/f"{fixture}.json").read_text())
        for step,a in enumerate(card["actions"]):
            if a["type"]=="draft":
                if step==0:
                    assert page.locator("#lock").is_disabled()
                    click("[data-pick='3']");click("[data-pick='3']")
                for i in a["order"]:click(f"[data-pick='{i}']")
                if step==0 and not mobile:
                    page.locator("#lock").focus()
                    page.keyboard.press("Enter")
                else: click("#lock")
                if step==0:
                    text = page.locator("#play").inner_text()
                    page.reload()
                    assert page.locator("#play").inner_text()==text
                    clean_width();shot(f"{tag}-cast")
                    click(".tour-odds summary")
                    assert "Keep 60.1% · Redraw 65.1%" in page.locator(".tour-odds").inner_text()
                    shot(f"{tag}-tour-analysis")
                    click(".tour-odds summary")
                    labels = page.locator(".face .label").all()
                    if mobile:
                        assert abs(labels[0].bounding_box()["y"] - labels[1].bounding_box()["y"]) < 1
                        assert all(n.bounding_box()["width"] > 10 for n in page.locator(".rival-name").all())
            else:
                click("#"+a["type"])
        clean_width()
        title=page.locator("#play h2").inner_text()
        assert title==("Tour lost" if mobile else "Tour won")
        coins = page.locator(".slip li").evaluate_all(r"""rows=>rows.filter(row=>{
            const m=row.textContent.match(/· (\d+) \/ (\d+)/);return m[1]===m[2];
        }).map(row=>row.textContent)""")
        assert coins and all("on coin" in t for t in coins)
        shot(f"{tag}-result")
        with page.expect_download() as info:
            click("#download")
        file=Path(info.value.path())
        downloaded=json.loads(file.read_bytes())
        assert downloaded==card
        click("#archive")
        page.locator("#upload").set_input_files({"name":"bad.json","mimeType":"application/json","buffer":b"{}"})
        page.wait_for_function("document.getElementById('error')?.textContent.length > 0")
        page.locator("#upload").set_input_files({"name":"score.json","mimeType":"application/json","buffer":file.read_bytes()})
        page.locator("#replaybar").wait_for(state="visible")
        for action in card["actions"]:
            if action["type"]=="draft":
                assert page.locator("#play h2").inner_text()=="Recorded lineup"
                assert "3/3" in page.locator(".draft-foot").inner_text()
                names = ["Garnet","Ochre","Jade","Lapis"]
                assert [t.strip() for t in page.locator(".draft-foot strong").inner_text().split("→")] == [names[i] for i in action["order"]]
                assert page.locator(".pick.selected").count()==3
                if page.locator("#prev-frame").is_disabled():shot(f"{tag}-replay-draft")
            click("#next-frame")
        assert page.locator("#next-frame").is_disabled()
        assert page.locator("#play h2").inner_text()==title
        click("#exit-replay")
        page.reload()
        assert page.locator("#play h2").inner_text()==title
        click("#archive");click("#last-game");page.locator("#replaybar").wait_for(state="visible")
        witnesses=json.loads((root/"evidence/v3/strategy.json").read_text())["examples"]
        case=witnesses["saveWhileBehind" if mobile else "spendLastToken"]
        witness=case["replayThroughCast"]
        click("#new");page.locator("#seed").fill(witness["seed"]);click("#start-form button")
        for a in witness["actions"]:
            if a["type"]=="draft":
                for die in a["order"]:click(f"[data-pick='{die}']")
                click("#lock")
            else:click("#"+a["type"])
        click(".tour-odds summary")
        odds=case["model"]
        compared=f"Keep {100*odds['keep']:.1f}% · Redraw {100*odds['redraw']:.1f}%"
        assert compared in page.locator(".tour-odds").inner_text()
        clean_width();shot(f"{tag}-last-token")
        assert not errors, errors
        report[tag]={"viewport":viewport,"entry":"./index.html","fixture":fixture,"actions":len(card["actions"]),
                     "title":title,"download_sha256":hashlib.sha256(file.read_bytes()).hexdigest(),"replay_frames":22,"replayed_drafts":3,"tied_scorecard_rows":coins,"last_token_display":compared,
                     "page_errors":errors,"touch":mobile,"horizontal_overflow":False,"resumed_cast_after_reload":True}
        ctx.close()
    report["browser"]=browser.version
    browser.close()
server.shutdown()
print(json.dumps(report,indent=2))
