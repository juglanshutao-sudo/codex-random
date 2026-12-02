"""Operate the shipped interface; independent temporary Chromium profile each run."""
import json
import os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from pathlib import Path
from playwright.sync_api import sync_playwright

here = Path(__file__).resolve().parent
class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass
server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=here.parent))
Thread(target=server.serve_forever, daemon=True).start()
url = f"http://127.0.0.1:{server.server_port}/"
witnesses = [json.loads(s)["witness"] for s in (here/"baselines.jsonl").read_text().splitlines()]
def record(p):
    return p.evaluate("JSON.parse(localStorage.getItem('emberline.reserve.v1'))")
def move(p, name):
    if name:
        p.locator(f'[data-square="{name}"]').click()
    p.locator("#advance").click()
with sync_playwright() as run:
    browser = run.chromium.launch(executable_path=os.environ.get("CHROMIUM","/usr/bin/chromium"),args=["--no-sandbox"])
    p=browser.new_page(viewport={"width":1280,"height":850},device_scale_factor=1)
    errors=[]
    p.on("pageerror",lambda e: errors.append(str(e)))
    p.goto(url)
    p.screenshot(path=here/"desktop.png",full_page=True)
    assert p.locator(".square").count()==48
    p.locator("#guide").click()
    assert p.get_by_role("dialog").is_visible()
    p.keyboard.press("Escape")
    p.locator('[data-square="A1"]').focus()
    p.keyboard.press("ArrowRight")
    assert p.locator(":focus").get_attribute("data-square")=="B1"
    p.keyboard.press("Enter")
    assert "B1" in p.locator(".instruction").inner_text()
    p.keyboard.press("Enter")
    assert "Select" in p.locator(".instruction").inner_text()
    for n,w in enumerate(witnesses):
        for i,name in enumerate(w["moves"]):
            move(p,name)
            if n==0 and i==0:
                before=record(p)
                p.reload()
                assert record(p)==before and "02" in p.locator("#turn").inner_text()
            if n==0 and i==1:
                p.screenshot(path=here/"midgame.png",full_page=True)
        assert str(w["score"]) in p.locator(".result").inner_text()
        p.locator("#watch").click()
        assert p.locator("#prev").is_disabled()
        for action in w["moves"]:
            p.locator("#forward").click()
            assert (action or "Held supplies") in p.locator(".result").inner_text()
        assert p.locator("#forward").is_disabled()
        p.locator("#prev").click()
        p.locator("#exitReplay").click()
        if n<2:p.locator("#nextReserve").click()
        if n==0:
            p.locator('[data-square="B2"]').click()
            before=record(p)
            p.locator("#journal").click();p.locator('[data-best="0"]').click()
            p.locator("#journal").click();p.locator('[data-last="0"]').click()
            p.locator("#exitReplay").click()
            assert "B2" in p.locator(".instruction").inner_text()
            assert p.locator(":focus").get_attribute("data-square")=="B2"
            assert before==record(p)
            p.locator('[data-square="B2"]').click()
    p.locator("#nextReserve").click()
    assert "3 of 3 reserves held" in p.locator("#dialogBody").inner_text()
    p.locator('[data-best="0"]').click()
    assert p.locator("#title").inner_text()=="Alder Basin"
    p.locator("#exitReplay").click()
    assert p.locator("#title").inner_text()=="Cinder Crown"
    p.locator("#journal").click();p.locator('[data-open="0"]').click()
    p.locator("#journal").click();p.locator("#reset").click();p.locator("#confirm").click()
    while p.locator("#advance").count(): move(p,None)
    assert "RESERVE LOST" in p.locator(".result").inner_text()
    assert record(p)["best"]["alder"]==witnesses[0]["moves"]
    p.reload()
    assert "RESERVE LOST" in p.locator(".result").inner_text()
    assert record(p)["last"]["alder"]!=record(p)["best"]["alder"]
    # At a lost patrol's opening, take the winning branch. Replays and saves stay byte-identical.
    before=p.evaluate("localStorage.getItem('emberline.reserve.v1')")
    p.locator("#watch").click();p.locator("#beginTrial").click()
    for action in witnesses[0]["moves"]: move(p,action)
    assert "Recorded" in p.locator(".trialTable").inner_text()
    assert p.locator(".trialTable tr").nth(1).inner_text().split()==["Outcome","Lost","Won"]
    assert p.locator(".trialTable tr").nth(2).inner_text().split()==["Points","229","325"]
    p.screenshot(path=here/"alternate.png",full_page=True)
    assert before==p.evaluate("localStorage.getItem('emberline.reserve.v1')")
    p.locator("#endTrial").click()
    assert "Opening position" in p.locator(".result").inner_text()
    p.locator("#forward").click();p.locator("#beginTrial").click()
    assert "02" in p.locator("#turn").inner_text()
    p.reload();assert "RESERVE LOST" in p.locator(".result").inner_text()
    assert before==p.evaluate("localStorage.getItem('emberline.reserve.v1')")
    assert not errors,errors
    m=browser.new_page(viewport={"width":390,"height":844},device_scale_factor=1,is_mobile=True,has_touch=True)
    m.goto(url);m.locator('[data-square="B5"]').tap()
    assert "B5" in m.locator(".instruction").inner_text()
    m.screenshot(path=here/"mobile.png",full_page=True)
    m.locator("#advance").tap()
    assert "02" in m.locator("#turn").inner_text()
    m.locator("#forecast").tap();assert not m.locator("#forecast").is_checked()
    assert m.evaluate("document.documentElement.scrollWidth===innerWidth")
    m.locator('[data-square="C3"]').tap();m.locator("#advance").tap()
    m.locator("#advance").tap();m.locator("#advance").tap()
    m.locator("#watch").tap();m.locator("#forward").tap()
    m.locator("#beginTrial").tap()
    # The B5 barrier is inherited. Omitting the second intervention loses the cabin.
    while m.locator("#advance").count(): m.locator("#advance").tap()
    assert m.locator(".trialTable tr").nth(1).inner_text().split()==["Outcome","Won","Lost"]
    m.screenshot(path=here/"alternate-mobile.png",full_page=True)
    assert m.evaluate("document.documentElement.scrollWidth===innerWidth")
    m.locator("#endTrial").tap()
    assert "B5" in m.locator(".result").inner_text()
    print("Desktop 1280×850, mobile 390×844: 3 campaign wins, 1 loss, reload, keyboard, touch, replay backwards/forwards, unlocks, best retention, nested replay preserves staged barrier and keyboard focus, alternative trial turns a loss into a win with byte-identical storage, no page errors.")
    browser.close()
