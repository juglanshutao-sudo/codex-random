"""Record real browser views and exercise form, drill-down, error recovery and CSV.

Optional dependency: python -m pip install playwright && python -m playwright install chromium
"""
import argparse
import csv
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from playwright.sync_api import sync_playwright, expect

ROOT=Path(__file__).resolve().parents[1]


def run(dest):
    dest.mkdir(exist_ok=True,parents=True)
    server=subprocess.Popen([sys.executable,"-B",str(ROOT/"booking.py"),"serve","--port","0"],
                            stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True)
    try:
        url=server.stdout.readline().strip()
        with sync_playwright() as engine:
            browser=engine.chromium.launch(executable_path=os.getenv("CHROME_PATH") or None,args=["--no-sandbox"])
            page=browser.new_page(viewport={"width":1360,"height":900})
            errors=[]
            page.on("pageerror",lambda exc:errors.append(str(exc)))
            page.goto(url)
            expect(page.locator("#best")).to_have_text("43")
            page.locator("body").evaluate("() => document.fonts.ready.then(() => true)")
            page.screenshot(path=dest/"desktop.png")
            page.get_by_role("button",name="检查 45 个订位").click()
            expect(page.locator("#selected")).to_have_text("订位 45 人")
            page.locator("[name=rho]").fill(".85")
            page.get_by_role("button",name="重算订位方案").click()
            expect(page.locator("#best")).to_have_text("41")
            expect(page.locator("#regret")).to_have_text("1.843")
            page.screenshot(path=dest/"high-rho.png")
            page.locator("[name=low]").fill("61")
            page.get_by_role("button",name="重算订位方案").click()
            expect(page.get_by_role("alert")).to_contain_text("候选下限")
            page.locator("[name=low]").fill("34")
            page.get_by_role("button",name="重算订位方案").click()
            expect(page.get_by_role("alert")).to_have_text("")
            with page.expect_download() as handle:
                page.get_by_role("button",name="下载指标 CSV").click()
            with TemporaryDirectory() as temp:
                file=Path(temp)/"scan.csv"
                handle.value.save_as(file)
                with file.open() as source:
                    rows=list(csv.DictReader(source))
                assert len(rows)==27 and rows[0]["bookings"]=="34"
            page.set_viewport_size({"width":390,"height":844})
            page.evaluate("window.scrollTo(0,0)")
            assert page.locator("html").evaluate("e=>e.scrollWidth<=window.innerWidth")
            cost = page.get_by_role("columnheader", name="期望损失")
            bounds = cost.bounding_box()
            assert bounds and 0 <= bounds["x"] and bounds["x"] + bounds["width"] <= 390
            expect(page.locator(".pan")).to_be_visible()
            page.screenshot(path=dest/"mobile.png",full_page=True)
            page.locator("[name=rho]").fill(".25")
            page.locator("[name=family]").select_option("shared")
            page.get_by_role("button",name="重算订位方案").click()
            expect(page.locator("#best")).to_have_text("44")
            expect(page.locator("#cross tr")).to_have_count(2)
            expect(page.locator("#cross tr").last).to_contain_text("4.448 (43)")
            page.locator("#cross").scroll_into_view_if_needed()
            page.screenshot(path=dest/"same-moments.png",full_page=True)
            assert not errors, errors
            browser.close()
    finally:
        server.terminate()
        server.wait(timeout=10)
    print("PASS: recalculation, alternate row, error recovery, CSV, 390px layout, four real Chromium screenshots")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--out",type=Path,default=ROOT/"evidence"/"screens")
    run(parser.parse_args().out)
