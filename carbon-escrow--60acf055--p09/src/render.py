"""Rebuild print PDFs and render the proof sheets; from any working directory."""
from pathlib import Path
import shutil
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
import fitz
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parents[1]

class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

with ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=ROOT)) as server, sync_playwright() as p:
    Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}"
    browser = p.chromium.launch(executable_path=shutil.which("chromium"), args=["--no-sandbox"])
    page = browser.new_page()
    for name, count in (("deck", 3), ("rules", 1)):
        page.goto(f"{base}/print/{name}.html")
        page.evaluate("document.fonts.ready")
        assert page.locator(".page").count() == count
        path = ROOT / "print" / (name + ".pdf")
        page.pdf(path=path, print_background=True, prefer_css_page_size=True, display_header_footer=False)
        with fitz.open(path) as doc:
            assert len(doc) == count
            for i, sheet in enumerate(doc):
                assert abs(sheet.rect.width - 595.3) < 2 and abs(sheet.rect.height - 841.9) < 2
                sheet.get_pixmap(matrix=fitz.Matrix(1.35, 1.35)).save(ROOT / "evidence" / f"{name}-{i+1}.png")
            print(name, count, doc[0].rect, "pt")
    browser.close()
