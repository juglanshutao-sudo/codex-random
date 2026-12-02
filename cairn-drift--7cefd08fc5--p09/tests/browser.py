"""Run from any directory. Pass an output directory to keep captures elsewhere."""
import json
from pathlib import Path
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
import shutil
import sys
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
out=Path(sys.argv[1]) if len(sys.argv)>1 else root/"evidence"
out.mkdir(parents=True,exist_ok=True)
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args): pass
server=ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=str(root)))
Thread(target=server.serve_forever,daemon=True).start()
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=shutil.which("chromium"),args=["--no-sandbox"])
    for name,width,height in [("desktop",1280,900),("narrow",390,844)]:
        page=browser.new_page(viewport={"width":width,"height":height},reduced_motion="reduce",has_touch=name=="narrow")
        errors=[]
        page.on("pageerror",lambda e: errors.append(str(e)))
        page.goto(f"http://127.0.0.1:{server.server_port}/index.html")
        page.locator("#board [data-key=D3]").click()
        assert "7 子" in page.locator("#preview").inner_text()
        assert "D3 → E2" in page.locator("#preview").inner_text()
        page.locator("#pin").click()
        if name=="desktop":
            page.locator("#board [data-key=C3]").focus()
            page.keyboard.press("ArrowUp")
            page.keyboard.press("Enter")
        else:
            page.locator("[data-goal=C2]").tap()
        assert "C3 → C2" in page.locator("#branches").inner_text()
        assert "随孤岛消失" in page.locator("#branches").inner_text()
        page.locator("#witness").select_option("D4")
        assert "D4 → E3" in page.locator("#preview").inner_text()
        page.evaluate("window.scrollTo(0,0)")
        page.screenshot(path=str(out/(name+"-compare.png")),full_page=True)
        overflow=page.evaluate("document.documentElement.scrollWidth > innerWidth")
        assert not overflow
        page.locator("#play").click()
        assert "C3 → C2" in page.locator("#history").inner_text()
        page.locator("#undo").click()
        assert page.locator("#history").inner_text()=="尚未落子"
        page.locator("#file").click()
        page.locator("#json").fill('{"format":"cairn-drift/1","study":"fork","moves":[null]}')
        page.locator("#load").click()
        assert "第 1 手" in page.locator("#filemsg").inner_text()
        page.locator("#json").fill((root/"examples/broken-ridge.json").read_text())
        page.locator("#load").click()
        page.locator("#play").click(); page.locator("#play").click()
        assert "盐白胜出" in page.locator("#turn").inner_text()
        page.locator("#file").click()
        with page.expect_download() as result:
            page.locator("#download").click()
        replay=json.loads(Path(result.value.path()).read_text())
        assert replay["moves"][-2:]==[None,None] and len(replay["moves"])==5
        assert not errors, errors
        print(f"{name}: compared two branches, inspected D4, committed, undid, rejected invalid ply, imported, double pass, downloaded 5 plies; overflow={overflow}; page errors={len(errors)}")
        page.close()
    browser.close()
