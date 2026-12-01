"""Browser workflow verification. Uses an ephemeral loopback HTTP server."""
from pathlib import Path
import shutil, tempfile, os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
import xml.etree.ElementTree as ET
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[1]
class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

with ThreadingHTTPServer(("127.0.0.1",0),partial(QuietHandler,directory=str(root))) as server, tempfile.TemporaryDirectory() as td, sync_playwright() as p:
    Thread(target=server.serve_forever,daemon=True).start()
    browser=p.chromium.launch(executable_path=os.environ.get("CHROMIUM") or shutil.which("chromium"),args=["--no-sandbox","--disable-dev-shm-usage"])
    page=browser.new_page(viewport={"width":1360,"height":900},accept_downloads=True)
    errors=[]
    page.on("pageerror",lambda exc:errors.append(str(exc)))
    page.goto(f"http://127.0.0.1:{server.server_port}/")
    page.evaluate("document.fonts.ready")
    page.screenshot(path=root/"evidence/desktop.png",full_page=True)
    assert page.locator("#total").inner_text()=="338"
    page.locator('[data-view="guide"]').click()
    page.locator("#mark").click()
    assert "1 / 38" in page.locator("#done").inner_text()
    page.reload()
    page.locator('[data-view="guide"]').click()
    assert "1 / 38" in page.locator("#done").inner_text()
    page.locator('[data-bit="0"]').click()
    assert "0 / 38" in page.locator("#done").inner_text()
    page.locator('[data-axis="cols"]').click()
    page.locator('[data-bit="4"]').click()
    page.locator('[data-view="regions"]').click()
    page.locator("#region-select").select_option(index=1)
    assert "mm²" in page.locator("#areas").inner_text()
    page.locator("summary").click()
    page.locator("#set-rows").fill("a01")
    page.locator("#settings button").click()
    assert "0 或 1" in page.locator("#form-error").inner_text()
    page.locator("#set-rows").fill("000")
    page.locator("#set-cols").fill("0000")
    page.locator("#set-pitch").fill("4.5")
    page.locator("#set-name").fill("方巾")
    page.locator("#settings button").click()
    assert page.locator("#size").inner_text()=="13.5 × 9"
    for ident,extension in [("save","json"),("paper","svg"),("score","txt")]:
        with page.expect_download() as info:
            page.locator("#"+ident).click()
        info.value.save_as(Path(td)/("out."+extension))
    xml=ET.parse(Path(td)/"out.svg").getroot(); ns={"s":"http://www.w3.org/2000/svg"}
    assert (xml.get("width"),xml.get("height"),xml.get("viewBox"))==("210mm","297mm","0 0 210 297")
    stitches=xml.findall(".//s:g[@id='stitches']/s:line",ns)
    assert len(stitches)==10
    assert all(abs(float(l.get("x2"))-float(l.get("x1")))+abs(float(l.get("y2"))-float(l.get("y1")))==4.5 for l in stitches)
    assert "V03 | 0-1" in (Path(td)/"out.txt").read_text()
    page.locator("#preset").select_option("1")
    page.locator("#file").set_input_files(str(Path(td)/"out.json"))
    assert page.locator("#name").inner_text()=="方巾"
    page.locator("#file").set_input_files({"name":"bad.json","mimeType":"application/json","buffer":b'{"rows": "1"}'})
    assert "当前稿件仍保留" in page.locator("#notice").inner_text() and page.locator("#name").inner_text()=="方巾"
    page.locator("#file").set_input_files(str(root/"fixtures/handkerchief.json"))
    assert page.locator("#name").inner_text()=="手帕补片"
    page.locator('[data-view="regions"]').click()
    page.screenshot(path=root/"evidence/regions.png",full_page=True)
    page.set_viewport_size({"width":390,"height":844})
    page.locator("#preset").select_option("0")
    page.locator('[data-view="cloth"]').click()
    page.locator('[data-axis="rows"]').click()
    page.evaluate("window.scrollTo(0,0)")
    page.screenshot(path=root/"evidence/mobile.png",full_page=True)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.locator('[data-bit="1"]').click()
    page.locator('[data-view="guide"]').click()
    page.locator("#pass-select").select_option("16")
    page.locator("#mark").click()
    assert "1 / 38" in page.locator("#done").inner_text()
    assert not errors,errors
    print("桌面/390px 编辑、区域面积、施工进度刷新及单线失效、输入错误恢复、稿件导入导出、A4 SVG 物理单位及逐针长度、TXT 回读全部通过。")
    browser.close()
