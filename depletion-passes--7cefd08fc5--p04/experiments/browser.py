"""Reproduce the desktop and mobile interactions in Chromium via Playwright."""
import argparse
from pathlib import Path
import shutil
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("out",type=Path)
out=parser.parse_args().out
out.mkdir(parents=True,exist_ok=True)
handler=partial(SimpleHTTPRequestHandler,directory=str(ROOT))
with ThreadingHTTPServer(("127.0.0.1",0),handler) as server, sync_playwright() as pw:
    threading.Thread(target=server.serve_forever,daemon=True).start()
    address=f"http://127.0.0.1:{server.server_port}"
    browser=pw.chromium.launch(executable_path=shutil.which("chromium"),args=["--no-sandbox"])
    for name,width,height in [("desktop",1200,850),("mobile",390,844)]:
        page=browser.new_page(viewport={"width":width,"height":height},reduced_motion="reduce")
        errors=[]
        page.on("pageerror", lambda err: errors.append(str(err)))
        page.goto(address)
        assert page.locator("#estimate").inner_text()=="21"
        page.select_option("#sample","3,5,12")
        assert "cap" in page.locator("#message").inner_text()
        page.fill("#counts","-1, 0")
        page.locator("#counts").press("Enter")
        assert page.locator("#results").is_hidden()
        assert "whole" in page.locator("#message").inner_text()
        page.select_option("#sample","77,50,37" if name=="desktop" else "3,5,12")
        page.locator("button").click()
        assert page.locator("#results").is_visible()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert not errors,errors
        page.screenshot(path=str(out/(name+".png")),full_page=True)
        print(name,page.locator("#message").inner_text(),page.locator("#bounds").inner_text())
        page.close()
    browser.close()
