"""Optional experience check: pip install playwright; Chromium must be on PATH."""
import shutil
from pathlib import Path
import sys
import tempfile
import threading
from http.server import ThreadingHTTPServer
from playwright.sync_api import sync_playwright
HERE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(HERE))
from proof import LocalDesk,verify
import json

def test():
    with ThreadingHTTPServer(("127.0.0.1",0),LocalDesk) as server, sync_playwright() as p, tempfile.TemporaryDirectory() as temp:
        thread=threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        browser=p.chromium.launch(executable_path=shutil.which("chromium"),args=["--no-sandbox"])
        url=f"http://127.0.0.1:{server.server_port}/"
        for name,w,height in [("desktop",1440,980),("mobile",390,844)]:
            page=browser.new_page(viewport={"width":w,"height":height},locale="zh-CN")
            page.goto(url)
            assert page.locator("article:visible").get_attribute("id")=="R1T3"
            page.screenshot(path=HERE/"evidence"/f"{name}.png")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            page.select_option("#picker","R1T2")
            page.reload()
            assert page.locator("article:visible").get_attribute("data-status")=="match"
            page.locator("summary").click()
            page.locator("[name=reference]").fill("R1T3")
            page.locator("[name=selected]").fill("R1T3,R1T4")
            page.get_by_text("重新核对",exact=True).click()
            assert page.locator("article:visible").get_attribute("id")=="R1T4"
            with page.expect_download() as download: page.click("#save")
            target=Path(temp)/"certificate.json"
            download.value.save_as(target)
            verify((HERE/"samples/pine-relay.xml").read_bytes(),json.loads(target.read_text()))
            page.emulate_media(media="print")
            assert not page.locator("aside").is_visible() and page.locator("article:visible").count()==1
            page.emulate_media(media="screen")
            saved_teams=page.locator("article").count()
            saved_selection=page.locator("[name=selected]").input_value()
            saved_ref=page.locator("[name=reference]").input_value()
            page.locator("summary").click()
            page.locator("[name=xml]").set_input_files({"name":"wrong.xml","mimeType":"application/xml","buffer":b"<broken"})
            page.get_by_text("重新核对",exact=True).click()
            assert page.get_by_text("未生成校样单",exact=True).is_visible()
            assert page.locator("article").count()==saved_teams
            assert page.locator("[name=reference]").input_value()==saved_ref
            assert page.locator("[name=selected]").input_value()==saved_selection
            page.get_by_text("返回并修正",exact=True).click()
            page.locator("summary").evaluate("(x)=>x.parentElement.open=true")
            page.locator("[name=xml]").set_input_files(HERE/"samples/purple-relay.xml")
            page.locator("[name=reference]").fill("")
            page.locator("[name=selected]").fill("")
            page.get_by_text("重新核对",exact=True).click()
            assert page.locator("article").count()==72
            page.close()
            print(f"{name} {w}x{height} PASS — diff, reload, baseline, print layout, JSON replay, invalid XML, return, 72-team import")
        browser.close()
        server.shutdown()

if __name__=="__main__": test()
