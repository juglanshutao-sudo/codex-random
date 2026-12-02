"""Optional screenshot/interaction test. Requires Playwright for Python and Chromium."""
from pathlib import Path
import os
from playwright.sync_api import sync_playwright
root = Path(__file__).resolve().parents[1]
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from functools import partial
from threading import Thread
class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass
server = ThreadingHTTPServer(("127.0.0.1",0), partial(QuietHandler,directory=root))
Thread(target=server.serve_forever,daemon=True).start()
url = f"http://127.0.0.1:{server.server_port}/index.html"
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.environ.get("CHROMIUM", "/usr/bin/chromium"), args=["--no-sandbox","--disable-dev-shm-usage"])
    for tag, viewport in [("desktop",{"width":1440,"height":900}),("mobile",{"width":390,"height":844})]:
        page = browser.new_page(viewport=viewport,has_touch=tag=="mobile",reduced_motion="reduce")
        errors=[]
        page.on("pageerror", lambda err: errors.append(str(err)))
        page.goto(url)
        page.evaluate("document.fonts.ready")
        assert page.locator("#double").inner_text()=="漏报双峰"
        page.screenshot(path=root/"evidence"/(tag+".png"))
        method=page.get_by_role("button",name="M₂ + M₄ 回归",exact=True)
        if tag=="mobile":
            method.tap()
        else:
            method.focus()
            page.keyboard.press("Enter")
        assert page.locator("#double").inner_text()=="正确报双峰"
        page.locator("#ratio").focus()
        page.keyboard.press("ArrowLeft")
        assert page.locator("#ratio").input_value()=="0.31"
        page.reload()
        assert page.locator("#ratio").input_value()=="0.31"
        assert method.get_attribute("aria-pressed")=="true"
        page.locator("#anomaly").check()
        page.get_by_role("button",name="查看整周期").click()
        page.locator("#cadence").select_option("75")
        assert page.locator("#zoom").get_attribute("aria-pressed")=="false"
        assert page.locator("#double").inner_text()=="误报双峰"
        assert page.locator(".fit-line").is_visible()
        scene_url=page.url
        page.get_by_role("link",name="实验记录").click()
        assert page.url==scene_url
        assert page.locator("#evidence").evaluate("(e)=>e===document.activeElement")
        page.reload()
        assert page.locator("#double").inner_text()=="误报双峰"
        page.evaluate("scrollTo({top:0,behavior:'instant'})")
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        if tag=="desktop": page.screenshot(path=root/"evidence"/"off-model.png")
        page.goto(url+"#b=broken&step=-5&method=nonsense")
        assert page.locator("#ratio").input_value()=="0.32"
        assert page.locator("#cadence").input_value()=="45"
        page.get_by_role("link",name="操作同观测反例").click()
        assert page.locator("#classes").inner_text()=="单峰 / 双峰"
        assert page.locator("#fits").inner_text()=="单峰 / 单峰"
        page.evaluate("scrollTo({top:0,behavior:'instant'})")
        page.screenshot(path=root/"evidence"/("paired-"+tag+".png"))
        slider=page.locator("#pulse")
        slider.focus()
        page.keyboard.press("Home")
        assert page.locator("#classes").inner_text()=="单峰 / 单峰"
        page.reload()
        assert slider.input_value()=="0"
        assert page.locator("#sample-diff").inner_text()=="0 mm"
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        assert not errors,errors
        print(tag,"keyboard/touch, plotted results, restored URL, corrupt URL, evidence navigation preserves false positive, paired pulse changes truth only, no horizontal overflow or JS errors")
        page.close()
    browser.close()
server.shutdown()
