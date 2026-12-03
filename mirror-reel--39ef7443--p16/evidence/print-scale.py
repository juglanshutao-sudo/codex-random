"""Download each extreme SVG from the UI and measure its Chromium A4 PDFs.

Requires Python Playwright, PyMuPDF and Chromium. --observe reports measurements
without asserting the fixed behavior so the same probe can measure V3.
"""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import shutil

import fitz
from playwright.sync_api import sync_playwright

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--observe", action="store_true", help="report measurements for an earlier version")
parser.add_argument("--project", type=Path, default=Path(__file__).resolve().parents[1])
args = parser.parse_args()

class Server(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        if self.path != "/proof.svg":
            return super().do_GET()
        data = self.server.svg
        self.send_response(200)
        self.send_header("Content-Type", "image/svg+xml")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

def print_measurements(page, margin):
    data = page.pdf(format="A4", landscape=True, scale=1,
                    margin={side:f"{margin}mm" for side in ("left","right","top","bottom")})
    with fitz.open(stream=data, filetype="pdf") as document:
        bounds = document[0].rect
        dimensions = (bounds.width * 25.4 / 72, bounds.height * 25.4 / 72)
        gauges = []
        for sheet in document:
            for drawing in sheet.get_drawings():
                segments = drawing["items"]
                if len(segments) != 3 or any(s[0] != "l" for s in segments):
                    continue
                left, gauge, right = [(s[1],s[2]) for s in segments]
                length = abs(gauge[0].x - gauge[1].x) * 25.4 / 72
                if (abs(gauge[0].y - gauge[1].y)<.01 and 40<length<60
                    and abs(left[0].x-left[1].x)<.01 and abs(right[0].x-right[1].x)<.01):
                    gauges.append(length)
        assert len(gauges)==1, f"Expected one calibration path, found {gauges}"
        return len(document), dimensions, gauges[0]

with ThreadingHTTPServer(("127.0.0.1",0), partial(Server,directory=args.project)) as server:
    Thread(target=server.serve_forever, daemon=True).start()
    base=f"http://127.0.0.1:{server.server_port}"
    with TemporaryDirectory() as out, sync_playwright() as engine:
        browser=engine.chromium.launch(executable_path=shutil.which("chromium"), args=["--no-sandbox","--disable-dev-shm-usage"])
        page=browser.new_page(accept_downloads=True)
        sheet=browser.new_page()
        page.goto(base)
        page.locator("#frames [aria-pressed=true]").wait_for()
        page.locator("#subject").select_option("marks")
        for count,diameter in ((8,160),(16,100)):
            page.locator("#count").select_option(str(count))
            page.locator("#diameter").select_option(str(diameter))
            page.locator("#frames [aria-pressed=true]").wait_for()
            for button in ("download","jig"):
                with page.expect_download() as result:
                    page.locator("#"+button).click()
                name=result.value.suggested_filename
                path=Path(out)/name
                result.value.save_as(path)
                server.svg=path.read_bytes()
                sheet.goto(base+"/proof.svg")
                for margin in (0,10):
                    pages,(w,h),gauge=print_measurements(sheet,margin)
                    print(f"{name} | requested margins {margin} mm | {pages} page(s) | {w:.2f} × {h:.2f} mm | gauge {gauge:.3f} mm",flush=True)
                    assert abs(w-297)<.7 and abs(h-210)<.7
                    if not args.observe:
                        assert pages==1 and abs(gauge-50)<.1
        browser.close()
    server.shutdown()
