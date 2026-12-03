"""Reproduce the two V1 blind-review viewports without scrolling for a readout."""
from pathlib import Path
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread
from playwright.sync_api import sync_playwright

base = Path(__file__).resolve().parents[1]
server=ThreadingHTTPServer(("127.0.0.1",4424),partial(SimpleHTTPRequestHandler,directory=base))
Thread(target=server.serve_forever,daemon=True).start()
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path="/usr/bin/chromium",args=["--no-sandbox"])
    for width,height in [(390,844),(320,640)]:
        page=browser.new_page(viewport={"width":width,"height":height},is_mobile=True,has_touch=True)
        page.goto("http://127.0.0.1:4424")
        canvas=page.locator("#measured")
        r=canvas.bounding_box()
        canvas.tap(position={"x":r["width"]*.35,"y":r["height"]*.5})
        readout=page.locator("#quick")
        assert "(28, 20)" in readout.inner_text(), readout.inner_text()
        y=readout.bounding_box()["y"]
        assert 0<=y and y+readout.bounding_box()["height"]<=height
        scroll=page.evaluate("scrollY")
        for label,coord in [("右移一格","(29, 20)"),("下移一格","(29, 21)"),("左移一格","(28, 21)"),("上移一格","(28, 20)")]:
            button=page.get_by_role("button",name=label)
            assert min(button.bounding_box()["height"],button.bounding_box()["width"])>=44
            button.tap()
            assert coord in readout.inner_text()
            assert page.evaluate("scrollY")==scroll
        print(width,height,readout.inner_text(),"feedback top",y,"scroll",scroll,"4 touch moves")
        page.screenshot(path=base/"evidence"/f"touch-{width}.png")
        page.locator("#hideFine").tap()
        assert not readout.is_visible()
        page.close()
    browser.close()
server.shutdown()
