"""Run from any directory. Requires Python Playwright plus a Chromium executable."""
import json
import threading
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent


def run():
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=ROOT))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}/"
    keys = dict(U="ArrowUp", R="ArrowRight", D="ArrowDown", L="ArrowLeft", W=".")
    solutions = [
        ("ULL", "WWRRRR"), ("DDDRRR", "WWWRRRRRRR"), ("UULLRRRR", "WWWRRWWRRRR"),
        ("UULLRRRRLLLL", "WWWRRWWRRWWRRR"), ("UURRLLLLRRRR", "WWWRRRRRDWWWDLL"),
    ]
    with sync_playwright() as pw, TemporaryDirectory() as tmp:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"), args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1250, "height": 830}, device_scale_factor=1)
        page.set_default_timeout(5000)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(url)
        for i,(record,live) in enumerate(solutions):
            assert page.locator("#stage").input_value()==str(i)
            for ch in record:
                page.keyboard.press(keys[ch])
            page.locator("#primary").click()
            for tick,ch in enumerate(live):
                page.keyboard.press(keys[ch])
                if i==3 and tick==8:
                    prior=page.locator("#clock").inner_text()
                    page.reload()
                    assert page.locator("#clock").inner_text()==prior
                    page.screenshot(path=ROOT/"evidence/desktop.png", full_page=True)
            assert page.locator("#scene").inner_text()=="放映成功"
            print(f"Reel {i+1}: keyboard recording {record}, live {live}, won")
            if i+1<len(solutions):
                page.locator("#primary").click()
        assert "5 / 5" in page.locator("#progress").inner_text()
        page.locator("#replay").click()
        page.locator("#forth").click()
        assert page.locator("#frame").inner_text()=="1 / 15"
        page.locator("#play").click()
        page.wait_for_function("Number(document.querySelector('#scrub').value)>1")
        page.locator("#play").click()
        page.locator("#close").click()
        with page.expect_download() as dl:
            page.locator("#export").click()
        saved=Path(tmp)/"export.json"
        dl.value.save_as(saved)
        assert json.loads(saved.read_text())==json.loads((ROOT/"evidence/final-reel.json").read_text())
        page.locator("#import").set_input_files({"name":"broken.json","mimeType":"application/json","buffer":b'{"stage":4}'})
        page.wait_for_function("document.querySelector('#notice').textContent.includes('载入失败')")
        assert page.locator("#scene").inner_text()=="放映成功"
        page.locator("#undo").click()
        assert page.locator("#scene").inner_text()!="放映成功"
        page.locator("#import").set_input_files(saved)
        page.wait_for_function("document.querySelector('#scene').textContent==='放映成功'")
        page.reload()
        assert page.locator("#scene").inner_text()=="放映成功"
        print("Mid-run reload, 5/5 completion, undo, playback/scrub, export/import, invalid-file recovery, reload verified.")
        mobile=browser.new_page(viewport={"width":390,"height":844}, device_scale_factor=1, has_touch=True,is_mobile=True)
        mobile.on("pageerror", lambda e: errors.append(str(e)))
        mobile.goto(url)
        for cmd in solutions[0][0]:
            mobile.locator(f'[data-move="{cmd}"]').tap()
        mobile.locator("#primary").tap()
        for cmd in "WWR":
            mobile.locator(f'[data-move="{cmd}"]').tap()
        mobile.screenshot(path=ROOT/"evidence/mobile.png",full_page=True)
        assert mobile.evaluate("document.documentElement.scrollWidth<=innerWidth")
        for cmd in "RRR":
            mobile.locator(f'[data-move="{cmd}"]').tap()
        assert mobile.locator("#scene").inner_text()=="放映成功"
        assert not errors, errors
        print("390px touch playthrough won; no horizontal overflow or page errors.")
        browser.close()


if __name__=="__main__":
    run()
