"""Run from any directory. Pass an output directory to keep captures elsewhere."""
import json
from pathlib import Path
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
import shutil
import sys
import tempfile
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
out=Path(sys.argv[1]) if len(sys.argv)>1 else Path(tempfile.mkdtemp(prefix="cairn-browser-"))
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
        # Reload a counterfactual from physical browser downloads in a fresh context.
        url=f"http://127.0.0.1:{server.server_port}/index.html"
        page.goto(url)
        page.locator("[data-goal=D3]").click()
        page.locator("#pin").click()
        page.locator("[data-goal=C2]").click()
        page.locator("[data-branch=pinned]").click()
        assert "+6" in page.locator("#line-value").inner_text()
        page.locator("#previous").click()
        assert page.locator("#previous").is_disabled()
        assert page.locator("#line-action").inner_text()=="分支起点"
        page.locator("#line-index").select_option("2")
        assert "强制停手" in page.locator("#line-effects").inner_text()
        page.locator("#analysis [data-close]").click()
        assert page.locator("#history").inner_text()=="尚未落子"
        page.locator("[data-branch=candidate]").click()
        if name=="narrow":
            page.locator("#next").tap()
        else:
            page.locator("#next").focus()
            page.keyboard.press("Enter")
        assert "墨绿 D3 → E2" == page.locator("#line-action").inner_text()
        assert page.locator("#line-w").inner_text()=="1" and page.locator("#line-b").inner_text()=="3"
        page.screenshot(path=str(out/(name+"-variation.png")))
        for frame in (2,5):
            page.locator("#line-index").select_option(str(frame))
            with page.expect_download() as result:
                page.locator("#export-line").click()
            path=out/(name+f"-branch-{frame}.json")
            result.value.save_as(path)
            fresh=browser.new_page()
            fresh.goto(url)
            fresh.locator("#file").click()
            fresh.locator("#json").fill(path.read_text())
            fresh.locator("#load").click()
            assert fresh.locator("#sw").inner_text()==page.locator("#line-w").inner_text()
            assert fresh.locator("#sb").inner_text()==page.locator("#line-b").inner_text()
            assert "2. D3 → E2" in fresh.locator("#history").inner_text()
            assert "墨绿，3 层" in fresh.locator("#board [data-key=E2]").get_attribute("aria-label")
            if frame==5:
                assert page.locator("#next").is_disabled()
                assert "墨绿胜出" in fresh.locator("#turn").inner_text()
                assert "5. 停手" in fresh.locator("#history").inner_text()
            fresh.close()
        page.locator("#analysis [data-close]").click()
        assert page.locator("#history").inner_text()=="尚未落子"
        page.locator("#study").select_option("still")
        page.locator("#play").click()  # Commit a real pass, so exported lines require the prefix.
        page.locator("#board [data-key=D3]").click()
        page.locator("[data-goal=C3]").click()
        page.locator("#analyse").click()
        with page.expect_download() as result:
            page.locator("#export-line").click()
        archived=json.loads(Path(result.value.path()).read_text())
        assert archived["moves"]==[None,["D3","C3"]]
        page.locator("#analysis [data-close]").click()
        page.locator("#undo").click()
        page.locator("#analyse").click()
        assert len(page.locator("#line-reply option").all())==5
        page.locator("#line-reply").select_option('["D3","C3"]')
        assert "墨绿 D3 → C3"==page.locator("#line-action").inner_text()
        page.locator("#line-index").select_option(index=len(page.locator("#line-index option").all())-1)
        assert "−8" in page.locator("#line-value").inner_text().replace("-","−")
        assert not errors, errors
        print(f"{name}: replayed pinned +6 and trial −1, reopened downloaded plies 2 and 5 in fresh contexts; retained committed prefix; explored one of five tied optimal replies; no live-game moves added by analysis")
        print(f"{name}: compared two branches, inspected D4, committed, undid, rejected invalid ply, imported, double pass, downloaded 5 plies; overflow={overflow}; page errors={len(errors)}")
        page.close()
    browser.close()
