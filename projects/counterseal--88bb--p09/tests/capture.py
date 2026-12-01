from pathlib import Path
import argparse
from host import host
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument("version", nargs="?", default="v1")
args = parser.parse_args()
with host() as url, sync_playwright() as runner:
    browser = runner.chromium.launch(executable_path="/usr/bin/chromium", args=["--no-sandbox"])
    for name, width, height in [("desktop",1280,800),("small",390,844)]:
        page = browser.new_page(viewport={"width":width, "height":height}, device_scale_factor=1)
        page.goto(url)
        page.get_by_role("button", name="Ink row", exact=False).first.wait_for()
        page.screenshot(path=ROOT/"evidence"/f"{args.version}-{name}.png", full_page=True)
        print(name, page.title(), page.locator("#wheel").bounding_box(), page.locator("#orderCount").inner_text())
        page.close()
    browser.close()
