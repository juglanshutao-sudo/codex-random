"""Replay the UI in Chromium and optionally save desktop/mobile/cusp screenshots."""
import argparse
import csv
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import shutil
import threading
from playwright.sync_api import sync_playwright, expect

ROOT=Path(__file__).resolve().parent

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--out",type=Path)
    args=ap.parse_args()
    if args.out: args.out.mkdir(parents=True,exist_ok=True)
    with ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=str(ROOT))) as srv, sync_playwright() as pw:
        threading.Thread(target=srv.serve_forever,daemon=True).start()
        exe=shutil.which("chromium") or shutil.which("google-chrome")
        browser=pw.chromium.launch(executable_path=exe,args=["--no-sandbox"])
        try:
            p=browser.new_page(viewport={"width":1350,"height":960},device_scale_factor=1)
            errors=[]
            p.on("pageerror",lambda e: errors.append(str(e)))
            url=f"http://127.0.0.1:{srv.server_port}"
            p.goto(url)
            expect(p.locator("#ra")).to_have_text("4")
            expect(p.locator("#rb")).to_have_text("0")
            expect(p.locator("#resolution")).to_contain_text("都舍入")
            expect(p.locator(".lost")).to_have_count(1)
            expect(p.locator("svg polyline")).to_have_count(4)
            p.evaluate("document.fonts.ready")
            if args.out: p.screenshot(path=args.out/"desktop.png",full_page=True)
            p.locator("#k").focus()
            p.keyboard.press("Home")
            for _ in range(3): p.keyboard.press("ArrowRight")
            expect(p.locator("#k")).to_have_value("5")
            expect(p.locator("#resolution")).to_contain_text("可区分")
            box=p.locator("#chart svg").bounding_box()
            p.locator("#chart svg").click(position={"x":box["width"]-15,"y":40})
            expect(p.locator("#k")).to_have_value("30")
            p.locator("#error").click()
            p.locator("[data-key=b]").uncheck()
            expect(p.locator("svg polyline")).to_have_count(3)
            p.locator("#case").select_option("absolute")
            p.locator("[data-x='0']").click()
            expect(p.locator("#truth")).to_have_text("未定义")
            expect(p.locator("#chart")).to_contain_text("不可导")
            if args.out: p.screenshot(path=args.out/"cusp.png",full_page=True)
            p.locator("#x").fill("9")
            expect(p.locator("#issue")).to_contain_text("有限数")
            expect(p.locator("#download")).to_be_disabled()
            p.locator("[data-x='-2']").click()
            expect(p.locator("#truth")).to_have_text("-1")
            p.locator("#case").select_option("exponential")
            p.locator("#precision").select_option("binary32")
            with p.expect_download() as grab: p.locator("#download").click()
            with open(grab.value.path()) as f:
                rows=list(csv.DictReader(f))
            assert len(rows)==29 and rows[0]["precision"]=="binary32" and rows[0]["case"]=="exponential"
            p.set_viewport_size({"width":390,"height":844})
            p.goto(url)
            expect(p.locator("#ra")).to_have_text("4")
            assert p.evaluate("document.documentElement.scrollWidth <= innerWidth")
            if args.out: p.screenshot(path=args.out/"mobile.png",full_page=True)
            p.locator("#precision").select_option("binary32")
            p.locator("#x").fill("1e-20")
            p.locator("#k").focus()
            p.keyboard.press("End")
            expect(p.locator("#ea")).to_contain_text("100%")
            expect(p.locator("#traces")).to_contain_text("非零因子乘积在当前精度下舍入为零")
            if args.out: p.screenshot(path=args.out/"underflow.png",full_page=True)
            p.set_viewport_size({"width":1350,"height":960})
            p.goto(url)
            expect(p.locator("#overlap")).to_contain_text("复步 A、真值")
            p.locator("#case").select_option("tilted")
            expect(p.locator("#rb")).to_have_text("5")
            expect(p.locator("#directions tr")).to_have_count(2)
            expect(p.locator("#traces .lost")).to_have_count(0)
            if args.out: p.screenshot(path=args.out/"nonzero-error.png",full_page=True)
            p.locator("#alpha").fill("-1")
            expect(p.locator("#rb")).to_have_text("3")
            p.locator("#case").select_option("invisible")
            expect(p.locator("#rb")).to_have_text("4")
            expect(p.locator("#directions tr").nth(0).locator("td").last).to_have_text("0")
            expect(p.locator("#directions tr").nth(1).locator("td").last).to_have_text("1")
            p.set_viewport_size({"width":390,"height":844})
            assert p.evaluate("document.documentElement.scrollWidth <= innerWidth")
            if args.out: p.screenshot(path=args.out/"direction-mobile.png",full_page=True)
            assert not errors,errors
            print("PASS: desktop/mobile, slider, plot click, layer switch, cusp, invalid input and CSV download.")
        finally:
            browser.close()
            srv.shutdown()
if __name__=="__main__":
    main()
