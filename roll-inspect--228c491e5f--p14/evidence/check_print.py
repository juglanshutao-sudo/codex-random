"""Optional print verification with Chromium, Playwright, and PyMuPDF."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread

import fitz
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "evidence"
EX = ROOT / "examples"


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def generate_cli_files(folder, label, lot, defects, contract, compare=None):
    out = folder / label
    command = [sys.executable, "-B", str(ROOT/"roll_inspect.py"), str(lot), str(defects),
               "--contract", str(contract), "--out", str(out)]
    if compare:
        command += ["--compare", str(compare)]
    subprocess.run(command, check=True)
    return out


def check():
    with TemporaryDirectory(dir=EVIDENCE) as scratch:
        work = Path(scratch)
        sample = generate_cli_files(work, "sample", EX/"lot.json", EX/"defects.csv", EX/"contract.json")
        fixture = EVIDENCE / "coincident"
        generate_cli_files(work, "coincident", fixture/"lot.json", fixture/"d.csv", fixture/"c.json")
        generate_cli_files(work, "comparison", EX/"lot.json", EX/"defects.csv", EX/"contract.json",
                           EX/"alternative-contract.json")
        server = ThreadingHTTPServer(("127.0.0.1",0),partial(QuietHandler,directory=str(work)))
        thread = Thread(target=server.serve_forever,daemon=True)
        thread.start()
        try:
            with sync_playwright() as pw:
                browser = pw.chromium.launch(executable_path="/usr/bin/chromium",args=["--no-sandbox"])
                page = browser.new_page()
                for label in ["sample","coincident","comparison"]:
                    url = f"http://127.0.0.1:{server.server_port}/{label}/report.html"
                    assert page.goto(url).status == 200
                    page.evaluate("document.fonts.ready")
                    doc = fitz.open(stream=page.pdf(format="A4", prefer_css_page_size=True,
                                    print_background=True), filetype="pdf")
                    print(label, doc.page_count, "A4 pages")
                    texts = []
                    for n, sheet in enumerate(doc,1):
                        assert 590 < sheet.rect.width < 602 and 835 < sheet.rect.height < 846
                        content = sheet.get_text()
                        texts.append(content)
                        margin = sheet.get_textbox(fitz.Rect(0,0,600,34)).strip()
                        page_number = sheet.get_textbox(fitz.Rect(0,812,600,848)).strip()
                        assert f"Page {n}" in page_number, (label,n,page_number)
                        if label == "coincident":
                            expected = "Boundary inspection / "+("LOT DISPOSITION" if n==1 else "R-1")
                        elif n == 1:
                            expected = "FIELD TRIAL 27 / LOT DISPOSITION"
                        elif label == "comparison" and "CONTRACT COMPARISON" in margin:
                            expected = "FIELD TRIAL 27 / CONTRACT COMPARISON"
                        else:
                            expected = "FIELD TRIAL 27 / "+("METRIC-20" if "METRIC-20" in margin else "REFERENCE-120")
                        assert expected in margin, (label,n,expected,margin)
                        if "Rechecked by" in content:
                            assert "Recheck date" in content and content.count(expected) >= 2, (label,n)
                        print(f"  page {n}: {margin} | {page_number} | signature {'yes' if 'Rechecked by' in content else 'no'}")
                    if label == "coincident":
                        assert page.locator("svg .map-badge").count() == 1
                        assert "G1 → S1, S2, S3" in " ".join(texts)
                        print("  One printed G1 badge; map key contains S1, S2, S3.")
                        assert len(texts)==2
                    elif label == "comparison":
                        assert "Changed running yards" in texts[-1]
                        assert "104/7" == json.loads((work/label/"inspection.json").read_text())["comparison"]["candidate"]["score_exact"]
                        assert any("METRIC-20" in t and "Rechecked by" in t for t in texts)
                    else:
                        assert sum("REFERENCE-120" in t and "Rechecked by" in t for t in texts)==1
                    if label in ("sample","coincident"):
                        doc.save(EVIDENCE/f"{label}-print.pdf")
                    doc.close()
                browser.close()
        finally:
            server.shutdown()
            thread.join()
            server.server_close()
        assert (sample/"report.html").read_bytes() == (EX/"packet"/"report.html").read_bytes()

if __name__ == "__main__":
    check()
