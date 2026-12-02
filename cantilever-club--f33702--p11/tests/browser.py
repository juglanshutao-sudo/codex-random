"""Exercise the real offline app, writing the desktop and phone evidence when requested."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
import json
import csv
from io import StringIO
import os
import shutil
from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument("--screenshots", action="store_true")
args = parser.parse_args()
shots = root / "evidence"
class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

server = ThreadingHTTPServer(("127.0.0.1",0),partial(QuietHandler,directory=str(root)))
Thread(target=server.serve_forever,daemon=True).start()
with sync_playwright() as playwright:
    exe = os.getenv("CHROMIUM_PATH") or shutil.which("chromium") or shutil.which("google-chrome")
    browser = playwright.chromium.launch(executable_path=exe, args=["--no-sandbox"])
    for phone in (False, True):
        ctx = browser.new_context(viewport={"width":390 if phone else 1440,"height":844 if phone else 960},
                                  is_mobile=phone,has_touch=phone,device_scale_factor=1, reduced_motion="reduce")
        page = ctx.new_page()
        errors = []
        page.on("pageerror",lambda error: errors.append(str(error)))
        page.goto(f"http://127.0.0.1:{server.server_port}/")
        page.locator("#scene .settled").first.wait_for()
        assert page.title().startswith("Cantilever Club")
        assert page.locator("#reach").inner_text()=="12"
        assert page.locator("#prediction").inner_text()=="Stable preview"
        assert page.locator("#previewreach").inner_text()=="Stack reach 22 cm"
        assert page.evaluate("document.documentElement.scrollWidth === innerWidth")
        if args.screenshots:
            page.screenshot(path=str(shots / ("mobile.png" if phone else "desktop.png")),full_page=True)
        click = lambda selector: page.locator(selector).tap() if phone else page.locator(selector).click()
        click('[data-joint="2"]')
        assert "J2" in page.locator("#scene").text_content()
        assert page.locator('[data-joint="2"]').get_attribute("aria-pressed")=="true"
        if not phone:
            for _ in range(13): page.keyboard.press("ArrowLeft")
            click("#starboard")
            assert page.locator("#offset").inner_text()=="-18 cm"
            assert page.locator("#prediction").inner_text()=="Stable preview"
            assert page.locator("#previewreach").inner_text()=="Stack reach 12 cm"
            click("#restart");click("#again")
        click("#rules")
        for _ in range(4): click("#nextGuide")
        assert not page.locator("dialog").is_visible()
        click("#rules");click("#nextGuide");click("#nextGuide")
        page.get_by_role("button",name="Study a failed joint").click()
        assert "J3 margin -0.73 cm" in page.locator("#terminal").inner_text()
        assert page.locator("#restart").is_disabled()
        if args.screenshots and not phone:
            page.screenshot(path=str(shots/"joint-study.png"),full_page=True)
        click("#compare")
        assert "Stable" in page.locator("#terminal").inner_text()
        assert "QUAY margin 4.84 cm" in page.locator("#terminal").inner_text()
        with page.expect_download() as download:
            click("#forces")
        forces=list(csv.DictReader(StringIO(Path(download.value.path()).read_text())))
        assert len(forces)==9 and forces[-2]["right_torque_kg_cm"]=="-8"
        click("#compare")
        assert "J3 margin -0.73 cm" in page.locator("#terminal").inner_text()
        click("#exit")
        if phone:
            for _ in range(4): click("#right")
        else:
            for _ in range(4): page.keyboard.press("ArrowRight")
        assert page.locator("#offset").inner_text()=="+16 cm"
        click("#lower")
        assert page.locator("#reach").inner_text()=="30"
        click('[data-slot="1"]')
        page.reload()
        assert page.locator('#count').inner_text()=="1"
        assert page.locator('[data-slot="1"]').get_attribute("aria-pressed")=="true"
        click("#lower")
        assert "Contract met" in page.locator("#terminal").inner_text()
        assert page.locator("#reach").inner_text()=="38"
        click("#logtab")
        click("#watch")
        for i in (1,2):
            click("#next")
            assert f"Frame {i} of 2" in page.locator("#terminal").inner_text()
        click("#prev")
        assert page.locator("#reach").inner_text()=="30"
        click("#exit")
        with page.expect_download() as download:
            click("#export")
        data=json.loads(Path(download.value.path()).read_text())
        assert data=={"v":1,"site":0,"seed":117,"moves":[[0,16,-1],[1,4,-1]]}
        click("#restart");click("#again")
        click("#contracts")
        page.locator("#file").set_input_files({"name":"run.json","mimeType":"application/json","buffer":json.dumps(data).encode()})
        click("#next");click("#exit")
        assert page.locator("#count").inner_text()=="0"
        # The same beam goes from stable to tipping when moving its ballast away from shore.
        for _ in range(8): click("#right")
        click("#starboard")
        assert page.locator("#prediction").inner_text()=="Will tip"
        click("#lower")
        assert "stack tipped" in page.locator("#terminal").inner_text()
        assert page.locator("#terminal").get_attribute("class")=="failed"
        assert "joint" in page.locator("#terminal").inner_text()
        assert page.locator("#prediction").inner_text()=="Stack tipped"
        if args.screenshots and not phone:
            page.screenshot(path=str(shots/"tipped.png"),full_page=True)
        click("#contracts")
        page.locator("#seed").fill("4321")
        click('[data-site="1"]')
        click("#logtab");assert "4321" in page.locator("#inspection").inner_text()
        assert page.locator("#site").inner_text()=="Salt Slip"
        click("#supporttab");click("summary")
        assert page.locator("tbody tr").count()==4
        assert errors==[],errors
        print(("mobile touch" if phone else "desktop keyboard"),"passed: guide, win, loss, restore, replay, import/export, custom seed, contact pick, lower-joint study, opposite ballast and CSV")
        ctx.close()
    browser.close()

server.shutdown()
