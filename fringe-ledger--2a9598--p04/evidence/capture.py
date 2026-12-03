"""Run real Chromium interactions, then record the resulting images."""
from pathlib import Path
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread
from playwright.sync_api import sync_playwright

base = Path(__file__).resolve().parents[1]
server = ThreadingHTTPServer(("127.0.0.1", 4424), partial(SimpleHTTPRequestHandler, directory=base))
Thread(target=server.serve_forever, daemon=True).start()
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path="/usr/bin/chromium", args=["--no-sandbox"])
    for name, width, height in [("desktop", 1440, 980), ("mobile", 390, 844)]:
        context = browser.new_context(viewport={"width": width, "height": height}, has_touch=name=="mobile", is_mobile=name=="mobile")
        page = context.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto("http://127.0.0.1:4424/")
        page.wait_for_selector("#scanRate:not(:empty)")
        page.locator("#amp").fill("0")
        assert page.locator("#scanRate").inner_text() == "0.0%"
        page.select_option("#step","256")
        assert page.locator("#qualityRate").inner_text() == "50.0%"
        page.select_option("#mask","split")
        assert "2 个连通分量" in page.locator("#notes").inner_text()
        assert page.locator("#qualityRate").inner_text() == "0.0%"
        page.locator("#reset").click()
        page.locator("#showCharges").check()
        canvas = page.locator("#measured")
        rect = canvas.bounding_box()
        point={"x":rect["width"]*.69, "y":rect["height"]*.55}
        if name == "desktop":
            canvas.click(position=point)
            before=page.locator("#coord").inner_text()
            canvas.press("ArrowRight")
            assert page.locator("#coord").inner_text()!=before
        else:
            canvas.tap(position=point)
            assert "(55, 22)" in page.locator("#coord").inner_text()
        if name=="mobile":
            page.locator("#hideFine").tap()
        page.locator("#edgePanel summary").click()
        assert "第一条错误边" in page.locator("#edgeDetail").inner_text()
        old=page.locator("#edgeDetail").inner_text()
        page.locator("#previousEdge").click()
        assert page.locator("#edgeDetail").inner_text()!=old
        page.locator("#findFirst").click()
        assert page.locator("#edgeDetail").inner_text()==old
        page.select_option("#baseline","column")
        assert page.locator("#scanRate").inner_text()!="29.6%"
        page.select_option("#baseline","scan")
        page.locator("#witnessPanel summary").click()
        assert "1600 个真值相差一周，0 个包裹值不同" in page.locator("#witnessDetail").inner_text()
        page.locator("#witnessB").click()
        assert page.locator("#step").input_value()=="256"
        if name=="mobile": page.locator("#hideFine").tap()
        page.locator("#witnessA").click()
        if name=="mobile": page.locator("#hideFine").tap()
        assert page.locator("#step").input_value()=="0"
        page.evaluate("document.activeElement.blur()")
        page.evaluate("scrollTo(0,0)")
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        assert len(page.locator("#summary tr").all())==4
        assert not errors, errors
        page.screenshot(path=base / "evidence" / (name+".png"),full_page=True)
        print(name, width, height, page.locator("#scanRate").inner_text(),page.locator("#qualityRate").inner_text(),page.locator("#coord").inner_text())
        context.close()
    browser.close()

server.shutdown()
