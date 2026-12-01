"""Capture genuine Chromium states. Requires Python Playwright and Chromium."""
from pathlib import Path
from localweb import local_site
import argparse
from playwright.sync_api import sync_playwright, expect
root=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument("stage",nargs="?",default="final")
args=parser.parse_args()
out=root/"evidence"/args.stage
out.mkdir(exist_ok=True)
with local_site(root) as url, sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path="/usr/bin/chromium",args=["--no-sandbox","--disable-dev-shm-usage"])
    for name,width,height in [("desktop",1400,970),("mobile",390,844)]:
        page=browser.new_page(viewport={"width":width,"height":height},is_mobile=name=="mobile",has_touch=name=="mobile",device_scale_factor=1)
        errors=[]
        page.on("pageerror",lambda err:errors.append(str(err)))
        page.goto(url)
        page.screenshot(path=out/(name+"-opening.png"),full_page=True)
        page.get_by_role("button",name="Scan next grain").click()
        page.get_by_role("button",name="Pearl lens").click()
        page.get_by_role("button",name="Scan next grain").click()
        page.get_by_role("button",name="Scan next grain").click()
        page.locator("[data-profile='1']").click()
        page.evaluate("window.scrollTo(0,0)")
        page.screenshot(path=out/(name+"-play.png"),full_page=True)
        if args.stage == "final":
            page.locator("#forecast summary").click()
            expect(page.locator("#forecastbody tbody tr")).to_have_count(2)
            page.screenshot(path=out/(name+"-forecast.png"),full_page=True)
        assert not errors,errors
        assert page.locator(".entry").count()==3
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        print(name,width,height,"3 real draws; lens changed; profile selected; no overflow or JS errors")
        page.close()
    browser.close()
