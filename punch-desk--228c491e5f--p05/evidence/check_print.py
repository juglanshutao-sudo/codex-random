"""Exercise an 80-control appeal across sheets in Chromium. Requires Playwright/PyMuPDF."""
import csv
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread

import fitz
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
with TemporaryDirectory() as tmp:
    event = Path(tmp, "event")
    event.mkdir()

    def table(name, rows):
        with (event / name).open("w", newline="", encoding="utf8") as f:
            csv.writer(f).writerows(rows)

    codes = list(range(31, 111))
    table("courses.csv", [("course", "controls"), ("Long", " ".join(map(str, codes)))])
    table("runners.csv", [("bib", "name", "course", "start", "finish"),
                           ("701", "Tori", "Long", 0, 200), ("702", "Lea", "Long", 0, 200)])
    table("punches.csv", [("bib", "position", "code", "time")] +
          [(bib, i, code, i if i != 5 else "") for bib in ("701", "702") for i, code in enumerate(codes, 1)])
    out = Path(tmp, "reports")
    subprocess.run([sys.executable, str(root / "punch_desk.py"), "score", str(event), "--out", str(out)], check=True)
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=str(out)))
    Thread(target=server.serve_forever, daemon=True).start()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"), args=["--no-sandbox"])
        page = browser.new_page()
        page.goto(f"http://127.0.0.1:{server.server_port}/appeals.html")
        with fitz.open(stream=page.pdf(format="A4", prefer_css_page_size=True), filetype="pdf") as doc:
            identities = []
            for pdf_page in doc:
                text = pdf_page.get_text()
                matches = [name for name in ("Tori", "Lea") if name in text]
                assert len(matches) == 1, (pdf_page.number + 1, matches)
                identities.extend(matches)
            assert min(identities.count(n) for n in ("Tori", "Lea")) >= 2
            print("All", len(doc), "sheets identified:", identities)
        browser.close()
    server.shutdown()
