"""Drive the real Mirador 4.3.0 chapter index against a local publication."""

import argparse
from functools import partial
from hashlib import sha256
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
from time import monotonic
from PIL import Image
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from threading import Thread

from playwright.sync_api import sync_playwright

MIRADOR_SHA256 = "38e6aefcf445ce7348838a954f5b76220b5ef03e6772a5998f77c32e541ddd84"
HOST = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>Canvas Folio in Mirador</title>
<link rel="icon" href="data:,"></head><body><div id="reader"></div>
<script src="/mirador.min.js"></script><script>
Mirador.viewer({id:"reader", windows:[{manifestId:location.origin+"/folio/manifest.json",
sideBarOpen:true,sideBarPanel:"canvas"}], window:{defaultView:"single"},
workspaceControlPanel:{enabled:false}});
</script></body></html>"""


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("bundle", type=Path, help="dist/mirador.min.js from mirador@4.3.0")
    cli.add_argument("--chromium", default="chromium")
    cli.add_argument("--screenshot", type=Path)
    args = cli.parse_args()
    assert sha256(args.bundle.read_bytes()).hexdigest() == MIRADOR_SHA256
    root = Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory() as temp:
        site = Path(temp)
        shutil.copyfile(args.bundle, site / "mirador.min.js")
        (site / "index.html").write_text(HOST, encoding="utf-8")
        with ThreadingHTTPServer(
            ("127.0.0.1", 0), partial(Quiet, directory=temp)
        ) as http:
            url = f"http://127.0.0.1:{http.server_port}"
            subprocess.run(
                [
                    sys.executable,
                    str(root / "folio.py"),
                    "build",
                    str(root / "example/inventory.json"),
                    str(site / "folio"),
                    "--base-url",
                    url + "/folio",
                ],
                stdout=subprocess.DEVNULL,
                check=True,
            )
            thread = Thread(target=http.serve_forever, daemon=True)
            thread.start()
            try:
                with sync_playwright() as driver:
                    browser = driver.chromium.launch(
                        executable_path=shutil.which(args.chromium),
                        args=["--no-sandbox", "--disable-dev-shm-usage"],
                    )
                    page = browser.new_page(
                        viewport={"width": 1152, "height": 800}, locale="en-US"
                    )
                    page.route(
                        "**/*",
                        lambda route: route.continue_()
                        if route.request.url.startswith(url + "/")
                        else route.abort(),
                    )
                    page.goto(url)
                    page.get_by_text("East pier", exact=True).wait_for()
                    page.get_by_text("1 of 3", exact=False).first.wait_for()
                    print("Mirador 4.3.0 / Chromium", browser.version)
                    print("Loaded chapter index: Observations > East pier, West pier")
                    with page.expect_response(
                        lambda res: res.url.endswith("/images/b-recto.png")
                        and res.status == 200
                    ):
                        page.get_by_text("West pier", exact=True).click()
                    page.get_by_text("3 of 3 • 2r · Late watch", exact=True).wait_for()
                    # The original 2r illustration has a distinctive blue-grey field.
                    # Count its actual rendered pixels in the browser screenshot.
                    deadline = monotonic() + 10
                    while True:
                        pixels = page.screenshot()
                        colors = (
                            Image.open(BytesIO(pixels))
                            .convert("RGB")
                            .getcolors(1152 * 800)
                        )
                        if any(
                            rgb == (141, 160, 161) and count > 200
                            for count, rgb in colors
                        ):
                            break
                        if monotonic() >= deadline:
                            raise AssertionError("West pier image was not painted")
                    print(
                        "Clicked West pier -> 3 of 3, 2r · Late watch; scan fetched and canvas drawn"
                    )
                    if args.screenshot:
                        args.screenshot.write_bytes(pixels)
                    page.get_by_text("East pier", exact=True).click()
                    page.get_by_text("1 of 3 • 1r · First light", exact=True).wait_for()
                    page.get_by_role("button", name="Next item").click()
                    page.get_by_text(
                        "2 of 3 • 1v · Turning tide", exact=True
                    ).wait_for()
                    print("Clicked East pier -> 1r; Next item -> 1v · Turning tide")
                    browser.close()
            finally:
                http.shutdown()
                thread.join()


if __name__ == "__main__":
    main()
