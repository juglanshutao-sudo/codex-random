"""Print reopened/sheet.svg as a standalone document and measure the PDF vectors.

Usage: python evidence/fdeep-r1/print_svg.py evidence/fdeep-r1/<run>
Requires Chromium on PATH, Playwright for Python and PyMuPDF. Exit 1 on failure.
"""
import argparse
import hashlib
import json
import shutil
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

import fitz
from playwright.sync_api import sync_playwright


MM_PER_POINT = 25.4 / 72


def gauges_on(page):
    """Find a horizontal line with a centered perpendicular tick at each end."""
    lines = []
    for drawing in page.get_drawings():
        items = drawing["items"]
        if drawing["type"] == "s" and len(items) == 1 and items[0][0] == "l":
            lines.append((drawing["color"], drawing["rect"]))
    gauges = []
    for color, horizontal in lines:
        if horizontal.height > 0.01 or horizontal.y0 < page.rect.height * 0.85:
            continue
        ticks = [
            r.x0 for c, r in lines
            if c == color and r.width < 0.01 and r.height > 1
            and abs((r.y0 + r.y1) / 2 - horizontal.y0) < 0.01
        ]
        if all(any(abs(x - t) < 0.01 for t in ticks) for x in (horizontal.x0, horizontal.x1)):
            gauges.append({
                "page": page.number + 1,
                "endpoints_pt": [list(horizontal.top_left), list(horizontal.top_right)],
                "length_mm": horizontal.width * MM_PER_POINT,
            })
    return gauges


def measure(data):
    with fitz.open(stream=data, filetype="pdf") as pdf:
        sizes = [[p.rect.width * MM_PER_POINT, p.rect.height * MM_PER_POINT] for p in pdf]
        gauges = [g for p in pdf for g in gauges_on(p)]
    a4_landscape = all(abs(w - 297) <= 0.5 and abs(h - 210) <= 0.5 for w, h in sizes)
    return {
        "page_count": len(sizes),
        "page_sizes_mm": sizes,
        "gauges": gauges,
        "passes": len(sizes) == 1 and a4_landscape and len(gauges) == 1
        and abs(gauges[0]["length_mm"] - 50) <= 0.1,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_folder", type=Path)
    args = parser.parse_args()
    run = args.run_folder.resolve()
    reopened = run / "reopened"
    source = (reopened / "sheet.svg").read_bytes()
    native_pdf = (reopened / "sheet.pdf").read_bytes()
    report = {
        "source": "reopened/sheet.svg",
        "native_source": "reopened/sheet.pdf",
        "svg_sha256": hashlib.sha256(source).hexdigest(),
        "native_pdf_sha256": hashlib.sha256(native_pdf).hexdigest(),
        "pymupdf": fitz.VersionBind,
        "settings": {"format": "A4", "landscape": True, "scale": 1,
                     "prefer_css_page_size": True, "print_background": True,
                     "display_header_footer": False},
        "pass_rule": "one 297 x 210 mm page (+/-0.5 mm); one 50 mm gauge (+/-0.1 mm)",
        "native_pdf": measure(native_pdf),
        "standalone_svg": [],
    }
    handler = partial(SimpleHTTPRequestHandler, directory=str(reopened))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as playwright:
                chrome = playwright.chromium.launch(executable_path=shutil.which("chromium"))
                report["chromium"] = chrome.version
                page = chrome.new_page()
                response = page.goto(f"http://127.0.0.1:{server.server_port}/sheet.svg")
                assert response.ok and response.body() == source
                assert page.evaluate("document.documentElement.localName") == "svg"
                for margin in (0, 10):
                    margins = dict.fromkeys(("top", "right", "bottom", "left"), f"{margin}mm")
                    data = page.pdf(**report["settings"], margin=margins)
                    result = {"requested_margin_mm": margin, **measure(data)}
                    if margin == 10:
                        proof = run / "svg-print-10mm.pdf"
                        proof.write_bytes(data)
                        result["pdf"] = proof.name
                    report["standalone_svg"].append(result)
                chrome.close()
        finally:
            server.shutdown()
    report["digital_print_pass"] = report["native_pdf"]["passes"] and all(
        r["passes"] for r in report["standalone_svg"]
    )
    raw = json.dumps(report, indent=2)
    (run / "print-svg.json").write_text(raw + "\n")
    print(raw)
    return 0 if report["digital_print_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
