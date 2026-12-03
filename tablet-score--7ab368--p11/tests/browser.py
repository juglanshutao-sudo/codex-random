"""Exercise setup, two rounds, grouped turns, portable project and worksheet."""
import argparse
import json
import shutil
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

def run(browser, url, width, capture):
    page = browser.new_page(viewport={"width":width,"height":880},accept_downloads=True)
    errs = []
    page.on("pageerror", lambda error: errs.append(str(error)))
    page.goto(url)
    assert page.locator("#name").inner_text()=="山涧回纹"
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    if capture:
        page.screenshot(path=ROOT/"evidence"/("mobile.png" if width<400 else "desktop.png"),full_page=True)
    page.locator("#cardno").select_option("0")
    page.locator('[data-hole="0"]').select_option("4")
    page.locator("#thread").select_option("Z")
    page.locator("#start").select_option("2")
    page.locator('[data-tab="turn"]').click()
    page.locator("#to").fill("4")
    page.locator('[data-pack="B"]').click()
    assert "卡 1–4 B" in page.locator("#readout").inner_text()
    page.locator("#fliprep").click()
    assert "第 2 轮" in page.locator("#readout").inner_text()
    page.locator('[data-tab="twist"]').click()
    assert [d.inner_text() for d in page.locator(".stat b").all()]==["-2","6","-4","6"]
    with TemporaryDirectory() as tmp:
        with page.expect_download() as dl: page.locator("#save").click()
        path=Path(tmp)/"working.json"
        dl.value.save_as(path)
        fields=json.loads(path.read_text())
        assert fields["cards"][0]=={"holes":[4,1,1,1],"thread":"Z","start":2}
        assert fields["picks"][0]=="B"*4+"F"*12
        with page.expect_download() as dl: page.locator("#export").click()
        sheet=Path(tmp)/"score.html"
        dl.value.save_as(sheet)
        assert "卡 1–4 B" in sheet.read_text()
        page.locator("#file").set_input_files(path)
        page.wait_for_function("document.querySelector('#status').textContent.includes('已打开')")
        page.reload()
        page.locator("#cardno").select_option("0")
        assert page.locator('[data-hole="0"]').input_value()=="4"
        page.locator("#file").set_input_files({"name":"broken.json","mimeType":"application/json","buffer":b'{}'})
        page.wait_for_function("document.querySelector('#status').textContent.includes('打开失败')")
        assert page.locator('[data-hole="0"]').input_value()=="4"
        page.locator("#show-sheet").click()
        assert page.frame_locator("#sheetframe").locator("table").count()==3
        page.locator("#close").click()
        page.locator("#settings").click()
        page.locator("#count").fill("6")
        page.locator("#length").fill("5")
        page.locator("#settingsform button").click()
        page.locator('[data-tab="turn"]').click()
        page.locator("#pickno").select_option("4")
        page.locator("#cardno").select_option("3")
        page.locator('[data-set="B"]').click()
        page.locator("#from").fill("2")
        page.locator("#to").fill("3")
        page.locator('[data-pack="B"]').click()
        assert [page.locator("#"+x).input_value() for x in ["from","to"]]==["2","3"]
        page.locator('[data-pack="F"]').click()
        with page.expect_download() as dl: page.locator("#save").click()
        assert json.loads(Path(dl.value.path()).read_text())["picks"][4]=="FFFBFF"
        page.locator("#weave").click()
        assert page.locator("#done").inner_text()=="0"
        for _ in range(6):
            page.locator("#nextwork").click()
        assert "第 2 轮 · 第 02 梭" in page.locator(".work-round").inner_text()
        page.locator("#prevwork").click()
        with page.expect_download() as dl: page.locator("#bookmark").click()
        checkpoint=Path(tmp)/"checkpoint.json";dl.value.save_as(checkpoint)
        assert json.loads(checkpoint.read_text())["done"]==5
        if capture:
            page.screenshot(path=ROOT/"evidence"/("mobile-v3-weave.png" if width<400 else "desktop-v3-weave.png"))
        page.reload();page.locator("#weave").click()
        assert page.locator("#done").inner_text()=="5"
        page.locator("#close").click()
        page.locator("#file").set_input_files(checkpoint)
        page.locator("#done").wait_for()
        assert "第 2 轮 · 第 01 梭" in page.locator(".work-round").inner_text()
        page.locator("#close").click()
        invalid=json.loads(checkpoint.read_text());invalid['done']=-1
        page.locator("#file").set_input_files({"name":"invalid.json","mimeType":"application/json","buffer":json.dumps(invalid).encode()})
        page.wait_for_function("document.querySelector('#status').textContent.includes('打开失败')")
        page.locator("#weave").click();assert page.locator("#done").inner_text()=="5"
    assert not errs,errs
    page.close()
    return {"width":width,"savedCards":len(fields["cards"]),"firstRow":fields["picks"][0],"errors":errs}

if __name__=="__main__":
    parser=argparse.ArgumentParser();parser.add_argument("--capture",action="store_true");args=parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=ROOT)) as server:
        Thread(target=server.serve_forever,daemon=True).start()
        with sync_playwright() as p:
            browser=p.chromium.launch(executable_path=shutil.which("chromium"),args=["--no-sandbox"])
            print(json.dumps([run(browser,f"http://127.0.0.1:{server.server_port}/",w,args.capture) for w in [1280,390]],ensure_ascii=False))
            browser.close()
        server.shutdown()
