"""Play the two extraction routes and the two failure outcomes through the UI."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json
import os
import shutil
from threading import Thread
from playwright.sync_api import expect, sync_playwright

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
        saved_key="lantern-descent.p14.game.v1"
        archive_checks={}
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
            expected_marker="dark" if outcome=="loss" else "surface"
            marker=page.locator(f'#routes [data-mark="{expected_marker}"]')
            assert marker.count()==1
            assert page.locator('#routes [data-mark="live"]').count()==0
            if outcome=="winch":
                assert page.locator('#routes [data-origin="winch"]').get_attribute('data-room')=="8"
                assert marker.get_attribute('data-room')=="0"
            page.screenshot(path=EV / (outcome + "-finish.png"),full_page=True)
            before_log=page.evaluate("(key)=>localStorage.getItem(key)",saved_key)
            page.get_by_role("button",name="回看行动日志").click()
            assert page.locator("dialog .log-count").inner_text()==f"行动 {len(demos[outcome])} / {len(demos[outcome])}"
            if outcome=="winch":
                with page.expect_download() as download:
                    page.get_by_role("button",name="下载日志 JSON").click()
                download.value.save_as(EV/"limestone-winch-log.json")
                assert json.loads((EV/"limestone-winch-log.json").read_text())==json.loads(before_log)
                assert "遗落孔雀石" in page.locator(".log-notes").inner_text()
                page.get_by_role("button",name="上一步").click()
                assert page.locator(".log-metrics dd").all_inner_texts()==["11 格","4 格","4 种"]
                assert "走回井口后余 7 格油" in page.locator(".log-notes").inner_text()
                assert page.locator('#log-routes [data-leg="last"]').count()==1
                page.screenshot(path=EV/"archive-play.png")
                page.get_by_role("button",name="下一步").click()
            if outcome=="loss":
                assert "灯灭遗失" in page.locator(".log-notes").inner_text()
            slider=page.get_by_role("slider")
            slider.focus();slider.press("Home")
            assert page.locator(".log-metrics dd").all_inner_texts()==["15 格","0 格","0 种"]
            assert page.locator("#log-routes g[data-room]").count()==4
            assert page.locator("#log-routes .hot").count()==0
            slider.press("End")
            assert page.locator("#log-routes [data-mark="+expected_marker+"]").count()==1
            page.keyboard.press("Escape")
            assert page.evaluate("(key)=>localStorage.getItem(key)",saved_key)==before_log
            archive_checks[outcome]=len(demos[outcome])+1
            page.reload()
            assert page.locator(".ending strong").inner_text()==title
        page.get_by_role("button",name="新洞区").click()
        page.get_by_label("洞区编号").fill("Basalt-12")
        page.get_by_role("button",name="进入洞区").click()
        assert "BASALT-12" in page.locator('#seed-tag').inner_text()
        page.locator("#choices .route").first.click()
        live_save=page.evaluate("(key)=>localStorage.getItem(key)",saved_key)
        page.get_by_role("button",name="读日志").click()
        fileinput=page.get_by_label("选取结案日志 JSON")
        fileinput.set_input_files({"name":"invalid.json","mimeType":"application/json","buffer":b'{"version":1,"seed":"LIMESTONE","actions":[8,"winch"]}'})
        expect(page.get_by_role("alert")).to_contain_text("无法读取")
        fileinput.set_input_files(EV/"limestone-winch-log.json")
        assert page.locator(".log-notes").inner_text()=="绞车减载，遗落孔雀石"
        page.keyboard.press("Escape");page.reload()
        assert page.evaluate("(key)=>localStorage.getItem(key)",saved_key)==live_save
        assert "BASALT-12" in page.locator('#seed-tag').inner_text()
        legacy='{"version":1,"seed":"LIMESTONE","actions":[1,4,5]}'
        page.evaluate("([key,val])=>localStorage.setItem(key,val)",[saved_key,legacy]);page.reload()
        assert "12" in page.locator("#oil").inner_text() and "3" in page.locator("#count").inner_text()
        page.locator('[data-to="8"]').click()
        assert json.loads(page.evaluate("(key)=>localStorage.getItem(key)",saved_key))["actions"]==[1,4,5,8]
        evidence["V1browserResume"]="restored original 3-action envelope and continued to room 8"
        evidence["archive"]={"frames":archive_checks,"importedAfterReject":True,"liveSaveUnchanged":True}
        phone=browser.new_context(viewport={"width":390,"height":844},device_scale_factor=1,is_mobile=True,has_touch=True,reduced_motion="reduce")
        mobile=phone.new_page();mobile.on("pageerror",lambda err: errors.append(str(err)));mobile.goto(url)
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
        compact={}
        for width,height in [(390,844),(320,568),(540,320)]:
            mobile.set_viewport_size({"width":width,"height":height})
            mobile.wait_for_function("Math.abs(document.querySelector('#routes').viewBox.baseVal.width-document.querySelector('#routes').clientWidth)<1")
            measured=mobile.locator("#routes").evaluate("""svg=>{
                const label=svg.querySelector('g[data-mark] text'), target=svg.querySelector('[data-target]');
                return {labelPx:label.getBoundingClientRect().height,targetPx:target.getBoundingClientRect().width,
                    overflow:document.documentElement.scrollWidth-innerWidth};
            }""")
            assert measured["labelPx"]>=12 and measured["targetPx"]>=43.9 and measured["overflow"]==0,measured
            compact[str(width)]=measured
        mobile.set_viewport_size({"width":320,"height":568})
        mobile.get_by_role("button",name="读日志").tap()
        mobile.get_by_label("选取结案日志 JSON").set_input_files(EV/"limestone-winch-log.json")
        mobile.get_by_role("button",name="上一步").tap()
        assert mobile.locator(".log-metrics dd").all_inner_texts()==["11 格","4 格","4 种"]
        assert mobile.locator("dialog").evaluate("el=>el.scrollWidth<=el.clientWidth")
        mobile.set_viewport_size({"width":390,"height":844})
        mobile.screenshot(path=EV/"mobile-archive.png")
        mobile.get_by_role("button",name="关闭").tap()
        map_target=mobile.locator("#routes [data-target]").first
        room_id=int(map_target.get_attribute("data-target"))
        map_target.tap()
        assert int(mobile.locator('#routes [data-mark="live"]').get_attribute("data-room"))==room_id
        evidence["mapTouch"]="touching the numbered SVG target moved to its corresponding route room"
        offline=browser.new_context(reduced_motion="reduce")
        requests=[]
        def local_only(route):
            requests.append(route.request.url)
            if route.request.url.startswith(url):
                route.continue_()
            else:
                route.abort()
        offline.route("**/*",local_only)
        local=offline.new_page();local.on("pageerror",lambda err: errors.append(str(err)));local.goto(url)
        offline.set_offline(True)
        local.get_by_role("button",name="读日志").click()
        local.get_by_label("选取结案日志 JSON").set_input_files(EV/"limestone-winch-log.json")
        local.get_by_role("button",name="上一步").click()
        assert local.locator(".log-metrics dd").all_inner_texts()==["11 格","4 格","4 种"]
        with local.expect_download() as copy:
            local.get_by_role("button",name="下载日志 JSON").click()
        assert json.loads(copy.value.path().read_text())==json.loads((EV/"limestone-winch-log.json").read_text())
        assert all(request.startswith(url) for request in requests)
        evidence["offline"]="loopback-only load, then Chromium offline mode, import / step / identical re-export"
        evidence["compactMap"]=compact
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
