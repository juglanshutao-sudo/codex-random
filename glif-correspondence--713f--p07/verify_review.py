"""Browser and CLI acceptance test for the two genuinely tied correspondence plans."""
import argparse
import json
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

from playwright.sync_api import sync_playwright

base = Path(__file__).resolve().parent
args = argparse.ArgumentParser()
args.add_argument("--screenshot",type=Path)
options = args.parse_args()
with tempfile.TemporaryDirectory() as td, sync_playwright() as pw:
    out = Path(td)
    pair = [str(base/"samples/ambiguity-a.glif"),str(base/"samples/ambiguity-b.glif")]
    patch, page = out/"patch.json",out/"review.html"
    def run(command):
        subprocess.run([sys.executable,"-B",str(base/"glifmatch.py"),*command],capture_output=True,text=True,check=True)
    run(["analyze",*pair,"-o",patch])
    run(["review",*pair,"--patch",patch,"-o",page])
    class QuietHandler(SimpleHTTPRequestHandler):
        def log_message(self,*args):
            pass
    server = ThreadingHTTPServer(("127.0.0.1",0),partial(QuietHandler,directory=out))
    Thread(target=server.serve_forever,daemon=True).start()
    browser = pw.chromium.launch(executable_path=shutil.which("chromium"),args=["--no-sandbox"])
    try:
        tab = browser.new_page(viewport={"width":1100,"height":850})
        errors = []
        tab.on("pageerror",lambda error: errors.append(str(error)))
        tab.goto(f"http://127.0.0.1:{server.server_port}/review.html")
        status = tab.locator("#status")
        assert "2 条" in status.inner_text() and tab.locator("#flags").input_value()==""
        tab.select_option("#choice0","0")
        tab.select_option("#choice1","0")
        assert "同一个目标" in status.inner_text() and tab.locator("#flags").input_value()==""
        tab.select_option("#choice0","1")
        assert status.get_attribute("data-valid")=="true"
        flags = shlex.split(tab.locator("#flags").input_value())
        assert flags == ["--choose","0:1:0","--choose","1:0:0"]
        at_half = tab.locator("#m path").first.get_attribute("d")
        tab.locator("#slider").fill("10")
        assert tab.locator("#weight").inner_text()=="1.0" and at_half!=tab.locator("#m path").first.get_attribute("d")
        tab.locator("#slider").fill("5")
        if options.screenshot:
            tab.screenshot(path=options.screenshot,full_page=True)
        run(["apply",*pair,"--patch",patch,*flags,"-o",out/"chosen"])
        point = ET.parse(out/"chosen/instance.glif").find(".//point")
        assert (float(point.get("x")),float(point.get("y")))==(-35,15)
        tab.set_viewport_size({"width":375,"height":780})
        assert tab.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        if options.screenshot:
            tab.screenshot(path=options.screenshot.with_stem(options.screenshot.stem+"-mobile"),full_page=True)
        tab.get_by_role("button",name="放大插值试排").click()
        assert tab.get_by_role("dialog").is_visible()
        assert tab.locator("#detail-plot").bounding_box()["width"]>300
        assert tab.locator("#detail-plot path").first.get_attribute("d")==at_half
        if options.screenshot:
            tab.screenshot(path=options.screenshot.with_stem(options.screenshot.stem+"-detail"),full_page=True)
        tab.get_by_role("button",name="关闭").click()
        assert not tab.get_by_role("dialog").is_visible()
        assert not errors
        print(json.dumps(dict(initially_blocked=True,duplicate_refused=True,selected=flags[1::2],
                              midpoint_first_point=[-35,15],slider_updates=True,mobile_width=375,full_width_inspection=True,
                              browser_errors=errors),indent=2))
    finally:
        browser.close()
        server.shutdown()
        server.server_close()
