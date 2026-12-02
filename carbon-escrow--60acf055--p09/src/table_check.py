"""Drive the scorer through two whole games, restore an exported file and capture play."""
from pathlib import Path
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from functools import partial
from threading import Thread
import json,shutil
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
with ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=ROOT)) as server,sync_playwright() as playwright:
    Thread(target=server.serve_forever,daemon=True).start()
    browser=playwright.chromium.launch(executable_path=shutil.which("chromium"),args=["--no-sandbox"])
    page=browser.new_page(viewport={"width":1120,"height":970},device_scale_factor=1)
    page.on("dialog",lambda d:d.accept())
    page.goto(f"http://127.0.0.1:{server.server_port}/index.html")
    err=[]
    page.on("pageerror",lambda e:err.append(str(e)))
    for filename,expected in [("01-night-shift.json",(26,5)),("03-register.json",(10,16))]:
        log=json.loads((ROOT/"examples"/filename).read_text())
        blank=dict(log,rounds=[])
        def upload(data):
            page.locator("#import").set_input_files({"name":"log.json","mimeType":"application/json","buffer":json.dumps(data).encode()})
            page.wait_for_function("document.querySelector('#import').value === ''")
        upload(blank)
        for i,r in enumerate(log["rounds"]):
            page.locator(f"#A{r['a']}").click()
            page.locator(f"#B{r['b']}").click()
            page.locator("#reveal").click()
            if filename.startswith("01") and i==1:
                assert "A 炭黑 +8" in page.locator("#guide").inner_text()
                page.screenshot(path=ROOT/"evidence"/"table-resolution.png", full_page=True)
            page.locator("#bank" if r['action']=='bank' else "#guess"+r['action']).click()
            if filename.startswith("01") and i==0:
                page.reload()
                assert "山口" in page.locator("#rack").inner_text()
                page.screenshot(path=ROOT/"evidence"/"table-desktop.png",full_page=True)
                page.set_viewport_size({"width":390,"height":844})
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                page.screenshot(path=ROOT/"evidence"/"table-mobile.png",full_page=True)
                page.set_viewport_size({"width":1120,"height":970})
            if i==2:
                before=page.locator("#rows").inner_text()
                upload(dict(blank,order=[1]*6))
                assert page.locator("#rows").inner_text()==before
        assert tuple(int(page.locator(k).inner_text()) for k in ["#sa","#sb"])==expected
        if filename.startswith("01"):
            assert page.locator("#message").inner_text()==""
            page.locator("#analysisRound").select_option("2")
            assert "8 组" in page.locator("#known").inner_text()
            assert [s.inner_text() for s in page.locator("#alternatives strong").all()]==["24 ∶ 7","24 ∶ 9","26 ∶ 5"]
            page.screenshot(path=ROOT/"evidence"/"replay-decision.png",full_page=True)
            page.set_viewport_size({"width":390,"height":844})
            page.locator("#analysisRound").select_option("5")
            assert "A 胜 0 组，B 胜 1 组" in page.locator("#known").inner_text()
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            page.locator("#analysis").screenshot(path=ROOT/"evidence"/"replay-mobile.png")
            page.set_viewport_size({"width":1120,"height":970})
        with page.expect_download() as saved:page.locator("#save").click()
        exported=json.loads(Path(saved.value.path()).read_text())
        assert exported==log
        page.locator("#undo").click()
        assert "第 6 轮" in page.locator("#round").inner_text()
        upload(exported)
        assert "六版清算" in page.locator("#round").inner_text()
        print(filename,expected,"six rounds clicked; JSON download matched; undo and restore verified")
    assert not err,err
    browser.close()
