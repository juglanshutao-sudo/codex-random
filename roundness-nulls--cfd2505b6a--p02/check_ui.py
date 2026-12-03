"""Exercise the offline demo. Optional dependency: Playwright and Chromium."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
import os
import shutil
from pathlib import Path

from playwright.sync_api import sync_playwright
from model import transfer

base = Path(__file__).resolve().parent
with ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler,directory=base)) as http, sync_playwright() as pw:
    Thread(target=http.serve_forever,daemon=True).start()
    browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM") or shutil.which("chromium"),args=["--no-sandbox"])
    for name, viewport in [("desktop",{"width":1200,"height":810}),("mobile",{"width":390,"height":844})]:
        page=browser.new_page(viewport=viewport,device_scale_factor=1)
        errors=[]
        page.on("pageerror",lambda e:errors.append(str(e)))
        page.goto(f"http://127.0.0.1:{http.server_port}/demo/")
        assert "盲阶" in page.locator("#verdict").inner_text()
        page.get_by_role("button",name="近盲布局").click()
        assert "近盲" in page.locator("#verdict").inner_text()
        assert "0.2481 µm" in page.locator("#uncertainty").inner_text()
        assert page.locator(".scale span").all_text_contents()==["1.8","0.9","0"]
        assert page.locator("#amp").inner_text()=="—"
        if name=="desktop":
            page.get_by_role("button",name="频带选角").click()
            page.get_by_role("button",name="5 阶，").click()
            assert abs(float(page.locator("#gain").inner_text())-abs(transfer([0,60,200],[5])[0]))<.001
            page.locator("#noise").focus()
            page.keyboard.press("Home")
            assert page.locator("#amp").inner_text()=="1.000"
            page.keyboard.press("ArrowRight")
            assert page.locator("#no").inner_text()=="0.01 µm"
        else:
            page.locator("#a").focus()
            page.keyboard.press("ArrowRight")
            assert page.locator("#ao").inner_text()=="120°"
            page.get_by_role("button",name="等距三角").click()
            assert "盲阶" in page.locator("#verdict").inner_text()
        page.locator("h1").scroll_into_view_if_needed()
        page.evaluate("window.scrollTo(0,0)")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert not errors,errors
        page.screenshot(path=base/("evidence/lab-"+name+".png"),full_page=True)
        page.get_by_role("tab",name="单阶实验").focus()
        page.keyboard.press("ArrowRight")
        assert page.get_by_role("tab",name="安装误差对照").get_attribute("aria-selected")=="true"
        assert "30 胜 · 0 平 · 18 负" in page.locator("#aggregate").inner_text()
        page.locator("#bound").select_option("0")
        assert "8、10 阶" in page.locator("#pair-body").inner_text()
        page.locator("#bound").select_option("2")
        page.locator("#replay-seed").select_option("85201")
        assert "增加 0.0263 µm" in page.locator("#comparison").inner_text()
        page.locator("#inversion").select_option("calibrated")
        assert "23 胜 · 0 平 · 25 负" in page.locator("#aggregate").inner_text()
        page.locator("#sigma").select_option("0.2")
        page.locator("#bound").select_option("4")
        assert "26 胜 · 0 平 · 22 负" in page.locator("#aggregate").inner_text()
        page.locator("#bound").select_option("2")
        page.locator("#sigma").select_option("0.06")
        page.locator("#inversion").select_option("nominal")
        if name=="desktop":
            page.locator("#replay-seed").select_option("85204")
        page.evaluate("window.scrollTo(0,0)")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert not errors,errors
        page.screenshot(path=base/("evidence/"+name+".png"),full_page=True)
        page.get_by_role("tab",name="安装误差对照").focus()
        page.keyboard.press("ArrowLeft")
        assert page.locator("#lab-panel").is_visible()
        print(name,"viewport",viewport,"page height",page.evaluate("document.documentElement.scrollHeight"),"passed")
        page.close()
    browser.close()
    http.shutdown()
