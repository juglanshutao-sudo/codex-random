"""Play the two extraction routes and the two failure outcomes through the UI."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json
import os
import shutil
from threading import Thread
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
EV = ROOT / "evidence"
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

def test():
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(ROOT)))
    Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}/"
    demos = json.loads((EV / "runs.json").read_text())["demo"]
    evidence = {}
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.environ.get("CHROMIUM") or shutil.which("chromium"), args=["--no-sandbox"])
        ctx = browser.new_context(viewport={"width": 1365, "height": 850}, reduced_motion="reduce")
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda err: errors.append(str(err)))
        page.goto(url)
        page.screenshot(path=EV / "desktop-start.png")
        page.get_by_role("button",name="玩法").click()
        assert page.get_by_text("勘探须知").is_visible()
        page.keyboard.press("Escape")
        for outcome in ("walk", "winch", "early", "loss"):
            if outcome != "walk":
                page.get_by_role("button",name="同洞重试").click()
            for index, action in enumerate(demos[outcome]):
                if isinstance(action, int):
                    route=page.locator(f'button[data-to="{action}"]')
                    if index%2 == 0:
                        page.keyboard.press(route.locator('b').inner_text())
                    else:
                        route.click()
                    if outcome == "walk" and index == 2:
                        before=page.locator("#journal").inner_text(),page.locator("#oil").inner_text(),page.locator("#box").inner_text()
                        page.reload()
                        assert before==(page.locator("#journal").inner_text(),page.locator("#oil").inner_text(),page.locator("#box").inner_text())
                        page.screenshot(path=EV / "desktop-play.png")
                else:
                    page.keyboard.press("r")
                    assert page.get_by_role("button",name="确认撤出").is_visible()
                    page.get_by_role("button",name="确认撤出").click()
            title=page.locator(".ending strong").inner_text()
            assert title=={"walk":"标本归档","winch":"标本归档","early":"提前收队","loss":"灯火熄灭"}[outcome]
            assert not page.locator("#actions").is_visible()
            evidence[outcome]=page.locator(".ending p").inner_text()
            page.screenshot(path=EV / (outcome + "-finish.png"))
            page.reload()
            assert page.locator(".ending strong").inner_text()==title
        page.get_by_role("button",name="新洞区").click()
        page.get_by_label("洞区编号").fill("Basalt-12")
        page.get_by_role("button",name="进入洞区").click()
        assert "BASALT-12" in page.locator('#seed-tag').inner_text()
        phone=browser.new_context(viewport={"width":390,"height":844},device_scale_factor=1,is_mobile=True,has_touch=True,reduced_motion="reduce")
        mobile=phone.new_page();mobile.goto(url)
        mobile.locator('#scout').tap()
        assert "照亮" in mobile.locator('#journal').inner_text()
        dest=mobile.locator('#choices button').first
        dest.tap()
        assert "抵达" in mobile.locator('#journal').inner_text()
        assert mobile.evaluate('document.documentElement.scrollWidth <= innerWidth')
        mobile.screenshot(path=EV/"mobile-play.png",full_page=True)
        mobile.locator('#extract').tap();mobile.get_by_role("button",name="继续探索").tap()
        assert mobile.locator('#route-head').inner_text()=="选择通道"
        evidence["mobile"]="390 × 844, touch scout / travel / cancel extraction, no horizontal overflow"
        evidence["reload"]="midgame ledger and oil identical; all four terminal saves restored"
        evidence["browser"]=browser.version
        evidence["errors"]=errors
        assert not errors
        browser.close()
    server.shutdown()
    (EV/"browser.json").write_text(json.dumps(evidence,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps(evidence,ensure_ascii=False,indent=2))
if __name__=="__main__":
    test()
