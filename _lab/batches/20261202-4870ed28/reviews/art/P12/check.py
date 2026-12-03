"""Replay a human lesson through board controls, persist it, and compare its history with the next round."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import os, subprocess
from playwright.sync_api import sync_playwright
ROOT=Path(os.environ["ART_PROJECT"]) if "ART_PROJECT" in os.environ else next(Path(__file__).resolve().parents[6].glob("pawn-apprentice--*"))
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
with sync_playwright() as pw, ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=str(ROOT))) as server:
    Thread(target=server.serve_forever,daemon=True).start()
    b=pw.chromium.launch(executable_path="/usr/bin/chromium",args=["--no-sandbox","--disable-dev-shm-usage"])
    ctx=b.new_context(viewport={"width":320,"height":730},has_touch=True,reduced_motion="reduce")
    page=ctx.new_page()
    errors=[]
    page.on("pageerror",lambda e:errors.append(str(e)))
    page.goto(f"http://127.0.0.1:{server.server_port}/")
    page.set_default_timeout(4500)
    def pos(n): return page.locator(f'[data-pos="{n}"]')
    def content(n): return page.locator("#"+n).inner_text()
    def touch(i,j): pos(i).tap();pos(j).tap()
    def click(n): page.locator("#"+n).click()
    click("rules");assert page.get_by_role("dialog").is_visible();page.keyboard.press("Escape")
    click("archive");print("empty archive",content("dialogBody").splitlines()[-1]);page.keyboard.press("Escape")
    click("oracleTab");print("opening",content("analysis").replace("\n"," | ")); assert "理论负，6 手" in content("analysis")
    pos(7).tap();assert pos(4).is_enabled();pos(7).tap();assert not pos(4).is_enabled()
    touch(7,4);print("first seed",content("seedLabel"),content("hint"))
    assert "C3→C2" in content("hint")
    page.reload();click("oracleTab");print("after refresh",content("analysis").replace("\n"," | "))
    touch(4,0);print("terminal:",content("status"),content("hint"))
    assert "C3→C2" in content("hint") and content("count")=="1"
    click("review");page.get_by_role("slider").focus();page.keyboard.press("Home")
    assert "开局" in content("hint")
    click("next");print("replay of unplayed draw",content("hint"),content("analysis").replace("\n"," | "))
    assert "本手抽中" not in content("analysis")
    click("leave");click("newRound");click("seedBtn");page.locator("#seedInput").fill("1962")
    page.get_by_role("button",name="保存种子").click();touch(7,4)
    print("same seed retraining",content("hint"),content("analysis").replace("\n"," | "))
    assert "C3→B2" in content("hint") and "此前剔除" in content("analysis") and "3 / 4" in content("analysis")
    click("archive");page.locator("[data-history='0']").click();click("oracleTab")
    print("earlier loss in permanent history",content("analysis").replace("\n"," | "))
    assert "4 / 4" in content("analysis") and "本局剔除" in content("analysis")
    click("leave");page.reload();assert "C3→B2" in content("hint")
    width=page.evaluate("({viewport:innerWidth,document:document.documentElement.scrollWidth})")
    print("320px layout",width,"page errors",errors);assert not errors
    assert width["viewport"]==width["document"]
    b.close();server.shutdown()
subprocess.run(["node","tests/core.mjs"],cwd=ROOT,check=True)
