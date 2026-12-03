"""Optional: exercise live forms on desktop and mobile, then inspect printable handoff."""
import argparse
import json
import shutil
import threading
from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import sync_playwright
from desk import ROOT, receipt_page, server
from ledger import Ledger


def capture(out):
    out.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory() as tmp, sync_playwright() as p:
        ledger = Ledger(Path(tmp)/"browser.sqlite",ROOT/"layout.json")
        with server(ledger,0) as http:
            worker=threading.Thread(target=http.serve_forever,daemon=True)
            worker.start()
            chromium=shutil.which("chromium") or shutil.which("chromium-browser")
            browser=p.chromium.launch(executable_path=chromium,args=["--no-sandbox"])
            page=browser.new_page(viewport={"width":1220,"height":850},device_scale_factor=1)
            page.goto(f"http://127.0.0.1:{http.server_port}")
            page.get_by_role("button",name="开启第 1 班").focus()
            page.keyboard.press("Enter")
            page.get_by_role("button",name="登记取车").first.click()
            page.set_viewport_size({"width":390,"height":844})
            page.screenshot(path=str(out/"mobile.png"))
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            page.get_by_role("button",name="登记取车").click()
            page.get_by_role("button",name="抵达下一站").click()
            page.get_by_role("button",name="登记送达").click()
            page.set_viewport_size({"width":1220,"height":850})
            page.screenshot(path=str(out/"desktop.png"))
            page.get_by_role("button",name="在本站交班").click()
            page.get_by_role("link",name="查看本班交接收据").click()
            first_receipt = page.locator("main").inner_text()
            page.get_by_role("link",name="返回交班簿").click()
            page.get_by_role("button",name="开启第 2 班 → 海港").click()
            page.get_by_role("button",name="抵达下一站").click()
            page.get_by_role("button",name="登记送达").click()
            page.get_by_role("button",name="在本站交班").click()
            page.reload()
            assert page.get_by_role("button",name="开启第 3 班").count()==1
            page.get_by_role("link",name="查看第 1 班交接收据").click()
            assert page.locator("main").inner_text() == first_receipt
            page.screenshot(path=str(out/"receipt-desktop.png"))
            page.set_viewport_size({"width":390,"height":844})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            page.screenshot(path=str(out/"receipt-mobile.png"))
            page.get_by_role("button",name="重印本班收据").focus()
            page.evaluate("window.print = () => { document.body.dataset.printed = 'yes' }")
            page.keyboard.press("Enter")
            assert page.locator("body").get_attribute("data-printed") == "yes"
            page.emulate_media(media="print")
            page.pdf(path=str(out/"receipt-shift-1.pdf"),format="A4",print_background=True)
            receipt=ledger.handoff(1)
            (out/"receipt-shift-1.json").write_text(json.dumps(receipt,indent=2,ensure_ascii=False)+"\n")
            (out/"receipt-shift-1.html").write_text(receipt_page(receipt,static=True))
            page.set_viewport_size({"width":1220,"height":850})
            page.set_content((out/"handoff.html").read_text(), wait_until="load")
            assert page.get_by_text("班单快照",exact=False).count()==1
            page.emulate_media(media="print")
            assert page.locator(".grid").is_hidden()
            assert page.locator("#manifest").is_visible()
            page.pdf(path=str(out/"handoff.pdf"),format="A4",print_background=True)
            browser.close()
            http.shutdown()
        print(json.dumps({"desktop":[1220,850],"mobile":[390,844],"keyboard_open":True,
            "mobile_overflow":False,"reload_completed_shift":ledger.state()["shift"],
            "reprinted_first_after_second":True,"receipt":receipt["number"],"offline_html_opened":True,"printed":"A4"},indent=2))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--out",type=Path,default=ROOT/"evidence")
    capture(parser.parse_args().out)
