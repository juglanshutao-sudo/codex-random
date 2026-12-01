"""Compare archived browser exports, then inspect a legal long position on a phone."""
import csv
import json
import re
import shutil
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright
import fitz

project_dir, files = map(Path, sys.argv[1:])
applied = json.loads((files / "applied.patch.json").read_text())
with (files / "handoff.csv").open(encoding="utf-8-sig", newline="") as src:
    rows = list(csv.DictReader(src))
pdf = fitz.open(files / "field-sheet.pdf")
text = "\n".join(p.get_text() for p in pdf)
occupied = set()
for record, row in zip(sorted(applied["entries"], key=lambda r: (r["universe"], r["start"])), rows, strict=True):
    u, start, count = record["universe"], record["start"], record["size"]
    end = start + count - 1
    assert (record["id"], str(u), str(start), str(end), row["Mode or purpose"], row["Position"]) == (
        row["ID"], row["Universe"], row["Start"], row["End"], record["label"], record["location"])
    assert all((u, i) not in occupied and 1 <= i <= 512 for i in range(start, end+1))
    occupied.update((u, i) for i in range(start, end+1))
    assert re.search(r'(?:^|\n)' + re.escape(row["ID"]) + r'\n' + f'{start:03}–{end:03}', text)
print(f"JSON/CSV/PDF: {len(rows)} records, {len(occupied)} nonoverlapping U/address pairs, {len(pdf)} A4 page")
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass
with ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=project_dir)) as server, sync_playwright() as pw:
    Thread(target=server.serve_forever, daemon=True).start()
    browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
    page = browser.new_page(viewport={"width":390, "height":844}, device_scale_factor=1)
    page.goto(f"http://127.0.0.1:{server.server_port}/")
    def width():
        return page.evaluate("document.documentElement.scrollWidth")
    page.locator("#records .regline").first.wait_for()
    original = width()
    page.locator("#records .regline").first.click()
    long_position = "LX1_UPSTAGE_RIGHT_" * 5
    page.locator("#epos").fill(long_position)
    page.get_by_role("button", name="Save record").click()
    print("390px viewport width before/after accepted", len(long_position), "character location:", original, width())
    print("Position edge", round(page.locator("#records .regline small").first.evaluate("(e)=>{let r=document.createRange();r.selectNodeContents(e);return r.getBoundingClientRect().right}")))
    browser.close()
