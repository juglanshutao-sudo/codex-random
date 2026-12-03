"""Replay desktop & mobile flows. Requires Chromium, Playwright and PyMuPDF."""
import json, os, shutil, tempfile, threading
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"evidence"
@contextmanager
def serve(folder):
    class Quiet(SimpleHTTPRequestHandler):
        def log_message(self,*args): pass
    server=ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=str(folder)))
    thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    try: yield f"http://127.0.0.1:{server.server_port}/"
    finally: server.shutdown();server.server_close()
def check(folder=ROOT,evidence=OUT):
    evidence.mkdir(parents=True,exist_ok=True)
    with serve(folder) as url, sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=shutil.which("chromium"), args=["--no-sandbox","--disable-dev-shm-usage"])
        page=browser.new_page(viewport={"width":1366,"height":920},accept_downloads=True)
        errors=[]
        page.on("pageerror",lambda err: errors.append(str(err)))
        page.goto(url+"index.html")
        page.evaluate("document.fonts.ready")
        assert page.locator("#plate text").get_by_text("漫过",exact=True).count() or "漫过" in page.locator("#plate").inner_text()
        page.locator("g[data-r='1'][data-c='1']").click()
        assert "R-B-2.2" in page.locator("#detail").inner_text()
        page.screenshot(path=evidence/"desktop.png")
        page.locator("button.st").nth(4).click()
        assert "收进" in page.locator("#plate").inner_text() and "L-B-2.2" in page.locator("#detail").inner_text()
        page.locator("button.st").nth(1).click()
        lines=page.locator("#editing").input_value()
        page.locator("#editing").fill(lines.replace("把","替"))
        page.locator("#apply").click()
        assert "C-F-1.2" in page.locator("#problems").inner_text()
        page.locator("#exportBtn").click()
        assert page.locator("[data-out=print]").is_disabled() and page.locator("[data-out=json]").is_enabled()
        page.locator("#close").click()
        page.locator("#problems").scroll_into_view_if_needed()
        page.screenshot(path=evidence/"conflict.png")
        page.locator("#editing").fill(lines)
        page.locator("#apply").click()
        assert page.locator("#problems").inner_text()==""
        page.locator("#recipeTab").click()
        page.locator("#editing").fill("{")
        page.locator("#apply").click()
        assert "输入未应用" in page.locator("#message").inner_text()
        page.locator("#file").set_input_files(str(folder/"exports/recipe.json"))
        assert page.locator("#lineTab").get_attribute("class")=="selected"
        page.locator("#exportBtn").click()
        with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as d:
            for key,name in [("json","recipe.json"),("front","front.svg"),("back","back.svg"),("book","readings.html"),("print","print.html")]:
                with page.expect_download() as event:page.locator("[data-out="+key+"]").click()
                target=Path(d)/name;event.value.save_as(target)
                if key=="json":
                    assert json.loads(target.read_text())==json.loads((folder/"exports"/name).read_text())
                else:assert target.read_text()==(folder/"exports"/name).read_text()
            press=browser.new_page()
            press.set_content((Path(d)/"print.html").read_text());press.evaluate("document.fonts.ready")
            press.pdf(path=folder/"exports/duplex.pdf",prefer_css_page_size=True,print_background=True,display_header_footer=False)
            press.set_content((Path(d)/"readings.html").read_text());press.evaluate("document.fonts.ready")
            press.pdf(path=folder/"exports/readings.pdf",prefer_css_page_size=True,print_background=True,display_header_footer=False)
            page.locator("#close").click()
            page.locator("#file").set_input_files(str(Path(d)/"recipe.json"))
        page.locator("button.st").nth(2).click();page.reload()
        assert page.locator("button.st").nth(2).get_attribute("aria-pressed")=="true"
        mobile=browser.new_page(viewport={"width":390,"height":844},is_mobile=True,device_scale_factor=1)
        mobile.goto(url+"index.html");mobile.evaluate("document.fonts.ready")
        mobile.locator("button.st").nth(4).click();mobile.locator("g[data-r='1'][data-c='1']").click()
        mobile.evaluate("scrollTo(0,0)")
        assert not mobile.evaluate("document.documentElement.scrollWidth>innerWidth")
        assert "L-B-2.2" in mobile.locator("#detail").inner_text()
        mobile.screenshot(path=evidence/"mobile.png")
        for w in [320,650,730,1024]:
            mobile.set_viewport_size({"width":w,"height":844})
            assert not mobile.evaluate("document.documentElement.scrollWidth>innerWidth"),w
        assert not errors,errors
        version=browser.version;browser.close()
        print(json.dumps({"chromium":version,"desktop":[1366,920],"mobile":[390,844],"no_horizontal_overflow":[320,390,650,730,1024],"downloaded_and_reopened":["recipe.json","front.svg","back.svg","readings.html","print.html"],"checks":["state-order","shared-surface-conflict","conflict-export-disabled","malformed-json","draft-repair","local-reload","mobile-pick","download-equivalence"],"page_errors":errors},ensure_ascii=False,indent=2))
if __name__=="__main__":
    import argparse
    cli=argparse.ArgumentParser()
    cli.add_argument("--folder",type=Path,default=ROOT);cli.add_argument("--evidence",type=Path,default=OUT)
    args=cli.parse_args();check(args.folder.resolve(),args.evidence.resolve())
