"""Exercise a complete game and replay by interacting with visible controls."""
import json, os, threading
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
out=Path(os.environ.get("UNDERTOW_EVIDENCE",root/"evidence"))
out.mkdir(parents=True,exist_ok=True)
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=root.parent))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f"http://127.0.0.1:{server.server_port}/{root.name}/index.html"
errors=[]
with sync_playwright() as api:
    browser=api.chromium.launch(executable_path=os.environ.get("CHROMIUM","/usr/bin/chromium"),args=["--no-sandbox","--disable-dev-shm-usage"])
    p=browser.new_page(viewport={"width":1366,"height":820},reduced_motion="reduce")
    p.on("pageerror",lambda e:errors.append(str(e)))
    p.goto(url,wait_until="networkidle");p.screenshot(path=out/"desktop.png")
    assert p.locator("#hand button:enabled").count()==3
    p.locator("#memory").click()
    assert p.locator(".memo-cell.mem-possible").count()==17
    assert p.locator(".memo-cell.mem-table").count()==1 and p.locator(".memo-cell.mem-mine").count()==6
    start_memory=p.locator("#memo-summary").inner_text()
    p.locator("#memo-back").click()
    p.locator("#rules").click();assert "收进自己的合约花色" in p.locator("dialog").inner_text();p.keyboard.press("Escape")
    p.locator("#hand button:enabled").first.focus();p.keyboard.press("Enter")
    assert p.locator("#advance").is_visible()
    p.locator("#report").click();first=p.locator("#log").input_value();p.keyboard.press("Escape")
    p.reload();p.locator("#report").click();assert first==p.locator("#log").input_value();p.keyboard.press("Escape")
    human=1
    while True:
        advance=p.locator("#advance")
        if advance.is_visible():
            advance.click()
            if p.locator("dialog").is_visible():
                if "开始下半潮" in p.locator("#after").inner_text():
                    p.screenshot(path=out/"reveal.png")
                    p.locator("#after").click()
                    p.locator("#memory").click()
                    assert p.locator(".memo-cell.mem-opponent").count()==6 and not p.locator(".memo-cell.mem-possible").count()
                    late_memory=p.locator("#memo-summary").inner_text()
                    p.screenshot(path=out/"notebook.png")
                    p.locator("#memo-back").click()
                else: break
        else:
            p.locator("#hand button:enabled").first.click();human+=1
    assert human==12
    settlement=p.locator("dialog").inner_text()
    p.locator("#after").click()
    game=json.loads(p.locator("#log").input_value());assert len(game["actions"])==35
    (out/"complete-game.json").write_text(json.dumps(game,ensure_ascii=False,indent=2)+"\n")
    terminal=p.locator("#replayframe").inner_text()
    p.locator("#log").fill('{"format":"undertow-1","seed":"x","actions":[99]}');p.locator("#load").click()
    assert "无法重放" in p.locator("#error").inner_text()
    p.locator("#log").fill(json.dumps(game));p.locator("#load").click()
    assert p.locator("#framecount").inner_text().startswith("0 / ")
    p.locator("#replaymemo").click()
    assert p.locator(".memo-cell.mem-possible").count()==18 and not p.locator(".memo-cell.mem-table").count()
    p.locator("#memo-back").click()
    assert p.locator("#framecount").inner_text()=="0 / 35"
    for _ in game["actions"]:p.locator("#forward").click()
    assert p.locator("#replayframe").inner_text()==terminal and p.locator("#traces tbody tr").count()==12
    p.locator("#prev").click();p.locator("#forward").click();p.keyboard.press("Escape")
    p.locator("#newdeal").click();p.locator("#newseed").fill("other-seed");p.locator("#newform button").click()
    assert p.locator("#seed").inner_text()=="other-seed"
    mobile=browser.new_page(viewport={"width":390,"height":844},device_scale_factor=1,has_touch=True,is_mobile=True,reduced_motion="reduce")
    mobile.goto(url,wait_until="networkidle");mobile.screenshot(path=out/"mobile.png")
    mobile.locator("#memory").tap();assert mobile.locator(".memo-cell").count()==24
    mobile.wait_for_timeout(250);mobile.screenshot(path=out/"notebook-mobile.png");mobile.locator("#memo-back").tap()
    mobile.locator("#hand button:enabled").last.tap();assert mobile.locator("#advance").is_visible()
    mobile.locator("#advance").tap()
    for w in (320,390,680,681,850,1080):
        p.set_viewport_size({"width":w,"height":800});assert p.evaluate("document.documentElement.scrollWidth===innerWidth"),w
    snapshots=[]
    for unicode_seed in ("太阳🌊","太阳🌴"):
        p.locator("#newdeal").click();p.locator("#newseed").fill(unicode_seed)
        p.locator("#newform button").click()
        snapshots.append(p.locator("#hand button").evaluate_all("(buttons)=>buttons.map(b=>b.dataset.card)"))
    assert snapshots[0]!=snapshots[1]
    assert not errors
    data={"browser":browser.version,"desktop":[1366,820],"touch":[390,844],"human_moves":human,"completed_tricks":12,"replayed_actions":35,"seed":game["seed"],"settlement":settlement,"replay_terminal":terminal,"keyboard":"Enter and Escape passed","reload":"same actions","invalid_card":"rejected","overflow_widths":[320,390,680,681,850,1080],"page_errors":errors}
    data["unicode_seed_distinct_visible_hands"]=snapshots
    data["notebook"]={"first_tide":start_memory,"second_tide":late_memory,"replay_frame_0":"18 possible, none on table; restored cursor 0 / 35","touch_cells":24}
    (out/"v3-browser.json").write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps(data,ensure_ascii=False,indent=2))
    browser.close()
server.shutdown()
