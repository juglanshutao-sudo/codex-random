"""Run the local-file listening workflow and capture desktop/mobile states."""
import argparse
import json
import shutil
import sys
from threading import Thread
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from serve import create_server


def run(root,out):
    out.mkdir(exist_ok=True,parents=True)
    with create_server(root) as server, sync_playwright() as pp:
        Thread(target=server.serve_forever,daemon=True).start()
        address=f"http://127.0.0.1:{server.server_port}/index.html"
        browser=pp.chromium.launch(executable_path=shutil.which("chromium"),args=["--no-sandbox","--autoplay-policy=no-user-gesture-required"])
        page=browser.new_page(viewport={"width":1280,"height":850},device_scale_factor=1)
        errors=[]
        page.on("pageerror",lambda exc:errors.append(str(exc)))
        page.goto(address)
        page.set_default_timeout(9000)
        page.wait_for_selector("#cues button")
        page.evaluate("document.fonts.ready")
        page.screenshot(path=str(out/"desktop.png"),full_page=True)
        page.click("#toggle")
        page.wait_for_function("Number(document.querySelector('#seek').value)>.3")
        page.click("#cues button:nth-child(3)")
        page.wait_for_function("Number(document.querySelector('#seek').value)>68")
        before=float(page.input_value("#seek"))
        page.click("[data-mode=galley]")
        page.wait_for_function("(document.querySelector('#status').textContent==='播放中') && Number(document.querySelector('#seek').value)>68.65")
        after=float(page.input_value("#seek"))
        assert abs(after-before)<2
        page.click("#toggle")
        stopped=float(page.input_value("#seek"))
        page.wait_for_timeout(350)
        assert float(page.input_value("#seek"))==stopped
        page.click("[data-mode=mono]")
        assert page.get_attribute("[data-mode=mono]","aria-pressed")=="true"
        assert page.text_content("#status")=="已暂停"
        page.focus("#seek");page.keyboard.press("Home");page.keyboard.press("ArrowRight")
        keytime=float(page.input_value("#seek"));assert 0<keytime<=.06
        page.click("summary")
        assert page.locator("#rows tr:visible").count()==6
        for anchor in page.locator(".sources a").all():
            assert (root/anchor.get_attribute("href")).is_file()
        page.click("summary")
        page.set_viewport_size({"width":375,"height":780})
        page.click("[data-mode=harbor]")
        page.click("#cues button:nth-child(6)")
        page.wait_for_function("Number(document.querySelector('#seek').value)>163.6")
        page.click("#toggle")
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        page.screenshot(path=str(out/"mobile.png"),full_page=True)
        page.route("**/audio/*.wav",lambda route:route.fulfill(status=404,body="missing"))
        page.goto(address+"?missing")
        page.click("#toggle")
        page.wait_for_function("document.querySelector('#status').textContent.includes('未能')")
        failed=page.text_content("#status")
        assert not errors,errors
        report={"engine":browser.version,"origin":"local HTTP","first_play_advanced":True,
                "before_switch_s":before,"after_switch_s":after,"pause_stable_s":stopped,
                "keyboard_seek_s":keytime,"score_rows":6,"mobile_width":375,
                "mobile_overflow":False,"missing_audio_status":failed,"uncaught_errors":errors}
        browser.close()
        server.shutdown()
    (out/"player.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
    print(report)


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--project",type=Path,default=ROOT)
    p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    run(a.project,a.out)
