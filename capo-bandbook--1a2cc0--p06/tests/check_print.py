"""Measure instrumental bars on screen and reopen actual Chromium A4 PDFs."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from threading import Thread

import fitz
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
p = argparse.ArgumentParser()
p.add_argument("--images", type=Path)
p.add_argument("--pdf", type=Path, help="keep the sample guitar PDF")
args = p.parse_args()


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


with tempfile.TemporaryDirectory() as td:
    base = Path(td)
    for name, source, key in [
        ("sample", ROOT/"samples/swing-low.cho", "F"),
        ("long", base/"long.cho", "Eb")
    ]:
        if name == "long":
            source.write_text("{title: Instrumental rehearsal}\n{key: C}\n|: [C/E] [G7] | [F6/9] | [%s] :|\n" % "Cadd9"
                              + ("[C] [G7] | [F6/9] | " * 14) + "[C] |\n", encoding="utf-8")
        subprocess.run([sys.executable,"-B",str(ROOT/"bandbook.py"),str(source),str(base/name),
                        "--key",key,"--capo","3"], check=True, stdout=subprocess.DEVNULL)
    server = ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=base))
    Thread(target=server.serve_forever,daemon=True).start()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"),args=["--no-sandbox"])
        tab = browser.new_page(viewport={"width":360,"height":740})
        for name in ("sample","long"):
            tab.goto(f"http://127.0.0.1:{server.server_port}/{name}/rehearsal.html")
            tab.select_option("#view","guitar")
            rows = tab.locator("#guitar .instrumental .measure").evaluate_all(
                """groups => groups.map(group => Array.from(group.children, el =>
                    [el.textContent, el.getBoundingClientRect().y]))""")
            assert all(max(y for _,y in group)-min(y for _,y in group)<1 for group in rows)
            assert tab.evaluate("document.documentElement.scrollWidth <= innerWidth")
            row_height = len({round(group[0][1]) for group in rows})
            if name == "sample":
                assert [item[0] for item in rows[2]] == ["D/A","A7","|"]
                if args.images:
                    args.images.mkdir(parents=True,exist_ok=True)
                    tab.screenshot(path=args.images/"mobile-guitar.png")
                assert tab.locator("#guitar .music .line .cell").count() > 0
            else:
                assert row_height > 2 and rows[0][0][0] == "|:" and rows[2][-1][0] == ":|"
            print(f"{name} mobile: {len(rows)} measures at {row_height} row positions; chord/bar tops agree within 1 px")
            for mode in ("concert","guitar","both"):
                tab.select_option("#view",mode)
                pdf = base/f"{name}-{mode}.pdf"
                tab.pdf(path=pdf, format="A4", prefer_css_page_size=True)
                with fitz.open(pdf) as doc:
                    assert len(doc) == (2 if mode == "both" else 1)
                    page = doc[-1]
                    text = page.get_text()
                    if mode == "concert":
                        assert "CONCERT CHART" in text and "GUITAR CHART" not in text
                    else:
                        assert "GUITAR CHART" in text
                    if name == "sample" and mode == "guitar":
                        words = page.get_text("words")
                        base_y = next(w[1] for w in words if w[4]=="D/A")
                        on_baseline = " ".join(w[4] for w in words if abs(w[1]-base_y)<1)
                        tokens = re.findall(r"[^\s|]+|\|", on_baseline)
                        assert tokens == ["D/F♯","|","G6/9","|","D/A","A7","|","D","|"], tokens
                        print("sample PDF reopened; common baseline:", " ".join(tokens))
                        if args.pdf:
                            shutil.copy(pdf,args.pdf)
            print(f"{name} A4 PDF reopened: concert 1 page, guitar 1 page, both 2 pages")
        browser.close()
    server.shutdown()
    server.server_close()
