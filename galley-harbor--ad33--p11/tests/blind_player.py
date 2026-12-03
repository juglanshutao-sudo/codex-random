"""Exercise both randomized-label orders, short clips, raw notes, export and retry."""
import argparse
import json
import shutil
import sys
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from serve import create_server


def run(out,root):
    out.mkdir(parents=True,exist_ok=True)
    with create_server(root) as server,sync_playwright() as pw:
        Thread(target=server.serve_forever,daemon=True).start()
        url=f"http://127.0.0.1:{server.server_port}/"
        browser=pw.chromium.launch(executable_path=shutil.which("chromium"),args=["--no-sandbox","--autoplay-policy=no-user-gesture-required"])
        page=browser.new_page(viewport={"width":1100,"height":970},device_scale_factor=1)
        errors=[];requests=[]
        page.on("pageerror",lambda e:errors.append(str(e)))
        page.on("request",lambda r: requests.append(r.url.split("/audio/windows/")[-1]) if "/audio/windows/" in r.url else None)
        page.goto(url);page.get_by_role("link",name="匿名对听六个手势").click()
        assert page.title()=="六段声音 · 匿名对听"
        assert not any(s in page.locator("body").inner_text() for s in ["码头","厨房","船","做饭","灶台"])
        assert not page.locator("#playDry").is_visible()
        page.click("#playA");page.wait_for_function("document.querySelector('#status').innerText==='播放中 · A'")
        page.wait_for_function("parseFloat(document.querySelector('#time').innerText)>.2")
        assert any("01/one.flac" in x for x in requests)
        page.click("#playB");page.wait_for_function("document.querySelector('#status').innerText==='播放中 · B'")
        assert float(page.locator("#time").inner_text().split()[0])<1
        assert any("01/two.flac" in x for x in requests)
        page.click("#stop")
        page.screenshot(path=str(out/"blind-desktop.png"),full_page=True)
        page.fill("#noteA","测试占位 A");page.fill("#noteB","测试占位 B");page.fill("#noteSame","测试占位，共同节奏。")
        page.click("#windows button:nth-child(6)");assert page.input_value("#noteA")==""
        page.click("#windows button:nth-child(1)");assert page.input_value("#noteA")=="测试占位 A"
        page.click("#reveal");assert page.locator("#answer").is_visible()
        assert "粗缆" in page.locator("#answer").inner_text()
        page.fill("#noteA","揭晓后修改的测试字")
        page.click("#playDry");page.wait_for_function("document.querySelector('#status').innerText==='播放中 · 原声'")
        page.click("#stop")
        with page.expect_download() as download:page.click("#save")
        exported=json.loads(Path(download.value.path()).read_text())
        first=exported["records"][0]
        assert first["pre_reveal"]["A"]=="测试占位 A" and first["A"]=="揭晓后修改的测试字"
        assert exported["first_reveal"]["cue"]==1 and first["before_any_reveal"]["A"]=="测试占位 A"
        assert first["plays"][2]["after_any_reveal"] and not first["plays"][0]["after_any_reveal"]
        assert first["plays"][2]["after_reveal"] and len(exported["records"])==6
        page.goto(url+"listen.html?order=ba&cue=6")
        page.set_viewport_size({"width":375,"height":780})
        before=len(requests)
        attempt=[0]
        def intermittent(route):
            attempt[0]+=1
            if attempt[0]==1:route.fulfill(status=404,body="missing")
            else:route.continue_()
        page.route("**/06/two.flac",intermittent)
        page.click("#playA")
        page.wait_for_function("document.querySelector('#status').innerText.includes('未能播放')")
        page.click("#playA");page.wait_for_function("document.querySelector('#status').innerText==='播放中 · A'")
        assert "06/two.flac" in requests[before:] and attempt[0]>=2
        page.wait_for_function("document.querySelector('#status').innerText.includes('已播完')",timeout=16000)
        page.click("#reveal");assert "碗" in page.locator("#answer").inner_text().splitlines()[0]
        page.click("#stop");page.screenshot(path=str(out/"blind-mobile.png"),full_page=True)
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        page.goto(url);page.locator("#cues button").nth(4).click()
        page.click("#openBlind");assert page.locator("#windowTitle").inner_text()=="第 5 段"
        assert not errors,errors
        report={"chromium":browser.version,"ab_pair":["01/one.flac","01/two.flac"],"ba_first":"06/two.flac",
                "restart_position_below_1s":True,"dry_hidden_until_reveal":True,"pre_reveal_preserved":True,
                "six_records_in_export":True,"window_ends_without_overrun":True,"main_anchor_link":5,"retry_requests":attempt[0],"mobile_width":375,
                "console_errors":errors,"test_notes":"脚本占位文字，非听者回答"}
        (out/"blind-player.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
        browser.close();server.shutdown()
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);p.add_argument("--project",type=Path,default=ROOT)
    a=p.parse_args();run(a.out,a.project)
