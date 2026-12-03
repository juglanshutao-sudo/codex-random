"""Walk through the local application. Optional dependencies: Playwright + Chromium."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
ap = argparse.ArgumentParser(description=__doc__)
ap.add_argument("destination", type=Path)
out = ap.parse_args().destination
out.mkdir(exist_ok=True, parents=True)
server = subprocess.Popen([sys.executable,"-u",str(ROOT/"booth.py"),"--port","0"],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True)
try:
    url = server.stdout.readline().strip().split()[-1]
    with sync_playwright() as api, TemporaryDirectory() as tmp:
        browser = api.chromium.launch(executable_path=shutil.which("chromium"),args=["--no-sandbox"])
        for name,w,h in [("desktop",1280,920),("mobile",390,844)]:
            page=browser.new_page(viewport={"width":w,"height":h},reduced_motion="reduce")
            page.goto(url)
            page.get_by_text("Rehearsal CPL loaded").wait_for()
            page.locator("#cpl").set_input_files(str(ROOT/"examples/midnight.xml"))
            page.locator("#start").fill("23:59:53")
            page.get_by_role("button",name="Build cue sheet").press("Enter")
            page.get_by_text("Loaded midnight.xml",exact=True).wait_for()
            assert page.get_by_text("00:00:05",exact=False).count() >= 1
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            page.screenshot(path=str(out/f"{name}.png"),full_page=True)
            with page.expect_download() as ev:
                page.get_by_text("JSON",exact=True).click()
            downloaded=Path(tmp)/f"{name}.json"
            ev.value.save_as(downloaded)
            assert json.loads(downloaded.read_text())["reels"][1]["markers"][0]["picture_unit"]=="168"
            page.emulate_media(media="print")
            assert not page.locator("form").is_visible()
            page.emulate_media(media="screen")
            page.locator("#start").fill("99:00:00")
            page.get_by_role("button",name="Build cue sheet").click()
            page.get_by_text("Use HH:MM:SS",exact=False).wait_for()
            assert not page.locator("article").is_visible()
            print(f"{name} {w}x{h}: file → build → midnight cue → JSON → print layout → invalid input; PASS")
            page.locator("#start").fill("23:59:53")
            page.locator("#cpl").set_input_files(str(ROOT/"examples/midnight-revised.xml"))
            page.get_by_text("Compare a previous CPL",exact=True).click()
            page.locator("#previous").set_input_files(str(ROOT/"examples/midnight.xml"))
            page.get_by_role("button",name="Compare versions").press("Enter")
            page.get_by_text("Compared midnight.xml → midnight-revised.xml",exact=True).wait_for()
            assert page.locator("tr").filter(has_text="FFEC").get_by_text("Clock 00:00:07 (+1d)", exact=True).is_visible()
            assert page.get_by_text("Ambiguous",exact=True).is_visible()
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            page.screenshot(path=str(out/f"revision-{name}.png"),full_page=True)
            with page.expect_download() as event:
                page.get_by_text("JSON",exact=True).click()
            event.value.save_as(downloaded)
            diff=json.loads(downloaded.read_text())
            assert diff["counts"]=={"removed":1,"added":1,"moved":2,"unchanged":1,"ambiguous":1}
            page.emulate_media(media="print")
            assert page.get_by_role("columnheader",name="Evidence",exact=True).is_visible()
            if name=="desktop":
                page.pdf(path=str(out/"revision-print.pdf"),format="A4")
            print(f"{name}: compare two uploaded CPLs → moved FFEC +2 s → repeated FFMC → JSON → print evidence; PASS")
            page.close()
        browser.close()
finally:
    server.terminate()
    server.wait()
