"""Exercise the served project, capture real Chromium evidence and verify print scale.

    python scripts/browser_check.py --out /tmp/tidal-evidence
Requires Python Playwright and Chrome/Chromium. pdftoppm optionally rasterises the
delivered PDF in addition to the browser-printed SVG proof.
"""
import argparse
import functools
import hashlib
import http.server
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import threading
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=Path("evidence/browser"))
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    handler = functools.partial(QuietHandler, directory=str(ROOT.parent))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}/{ROOT.name}/"
    checks = []
    errors = []
    try:
        with sync_playwright() as playwright:
            exe = os.environ.get("CHROME_BIN") or next(
                (p for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser")
                 if (p := shutil.which(name))), None
            )
            browser = playwright.chromium.launch(executable_path=exe, args=["--no-sandbox"])
            page = browser.new_page(viewport={"width": 1440, "height": 960},
                                    device_scale_factor=1, reduced_motion="reduce",
                                    accept_downloads=True)
            page.on("pageerror", lambda err: errors.append(str(err)))
            page.on("response", lambda r: errors.append(f"{r.status} {r.url}") if r.status >= 400 else None)
            page.goto(url, wait_until="networkidle")
            page.locator("#stage polygon").first.wait_for()
            page.evaluate("document.fonts.ready")
            assert page.locator("#stage polygon").count() == 56
            page.screenshot(path=str(out / "desktop.png"), full_page=True)
            checks.append("default scene has 56 physical panels")
            for i, name in enumerate(("rising", "full", "ebbing")):
                page.locator(f'[data-index="{i}"]').click()
                assert page.locator("#get-pdf").get_attribute("href") == f"patterns/{name}.pdf"
                for side, angle in (("A", "0"), ("B", "180")):
                    page.locator(f'[data-view="{side}"]').click()
                    assert page.locator("#azimuth").input_value() == angle
                    assert page.locator("#scan-side").input_value() == side
                with page.expect_download() as download_info:
                    page.locator("#get-pdf").click()
                data = Path(download_info.value.path()).read_bytes()
                assert data == (ROOT / "patterns" / f"{name}.pdf").read_bytes()
                assert b"/MediaBox [0 0 841.89 595.276]" in data
                checks.append(f"{name} A/B orientation and A4 PDF")
            page.locator('[data-index="1"]').click()
            page.locator('[data-mode="projection"]').click()
            page.locator('[data-view="B"]').click()
            before = page.locator("#stage").inner_html()
            page.locator("#azimuth").focus()
            page.keyboard.press("ArrowLeft")
            assert page.locator("#azimuth").input_value() == "179"
            assert before != page.locator("#stage").inner_html()
            page.locator('[data-view="B"]').click()
            page.screenshot(path=str(out / "projection.png"), full_page=True)
            before_chart = page.locator("#chart").inner_html()
            page.locator("#scan-axis").select_option("elevation")
            assert before_chart != page.locator("#chart").inner_html()
            page.locator('[data-mode="fold"]').click()
            assert page.locator("#fold").is_visible()
            before = page.locator("#stage").inner_html()
            page.locator("#fold").focus()
            page.keyboard.press("End")
            assert page.locator("#fold").input_value() == "100"
            assert before != page.locator("#stage").inner_html()
            page.keyboard.press("Home")
            page.screenshot(path=str(out / "unrolled.png"), full_page=True)
            page.locator("#reset").click()
            assert page.locator("#azimuth").input_value() == "32"
            rect = page.locator("#stage").bounding_box()
            x, y = rect["x"] + rect["width"] / 2, rect["y"] + rect["height"] / 2
            page.mouse.move(x, y)
            page.mouse.down()
            page.mouse.move(x + 75, y, steps=6)
            page.mouse.up()
            assert page.locator("#azimuth").input_value() != "32"
            checks.append("projected overlay, camera orbit drag, error axes and hinge slider")
            for width in (390, 320):
                page.set_viewport_size({"width": width, "height": 844})
                page.locator('[data-index="2"]').click()
                page.locator('[data-view="A"]').click()
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                assert page.locator("#get-pdf").is_visible()
                if width == 390:
                    page.evaluate("scrollTo(0,0)")
                    page.screenshot(path=str(out / "mobile.png"), full_page=True)
            checks.append("390 and 320 CSS pixel viewport")
            # Print the actual SVG at native page size. PDF bytes above are a separate static product.
            svg = (ROOT / "patterns" / "rising.svg").read_text()
            proof = browser.new_page(viewport={"width": 1123, "height": 794})
            proof.set_content("<style>@page{size:297mm 210mm;margin:0}*{box-sizing:border-box}"
                              "body{margin:0}svg{display:block;width:297mm;height:210mm}</style>" + svg)
            box = proof.locator("svg").bounding_box()
            assert abs(box["width"] * 25.4 / 96 - 297) < .05
            bar = proof.locator('path[d="M140 185 L190 185"]')
            assert abs(bar.evaluate("(p)=>p.getTotalLength()") - 50) < .001
            proof.screenshot(path=str(out / "print-sheet.png"))
            proof.pdf(path=str(out / "browser-print.pdf"), prefer_css_page_size=True,
                      print_background=True)
            data = (out / "browser-print.pdf").read_bytes()
            assert len(re.findall(rb"/Type\s*/Page\b", data)) == 1
            size = re.search(rb"/MediaBox\s*\[\s*0\s+0\s+([\d.]+)\s+([\d.]+)", data)
            assert size and abs(float(size[1]) * 25.4 / 72 - 297) < .6
            assert abs(float(size[2]) * 25.4 / 72 - 210) < .6
            checks.append("native 50 mm bar and one-page landscape browser PDF")
            for name in ("rising", "full", "ebbing"):
                sheet = (ROOT / "patterns" / (name + ".svg")).read_text()
                proof.set_content('<style>*{box-sizing:border-box}body{margin:0}svg{display:block;width:297mm;height:210mm}</style>' + sheet)
                assert proof.locator('path[fill="#e8ede6"]').count() == 14
                assert proof.locator('path[fill="#e0e9e2"]').count() == 15
                assert proof.get_by_text("END FLAP", exact=True).count() == 1
                await_fonts = proof.evaluate("document.fonts.ready.then(()=>true)")
                assert await_fonts
                proof.screenshot(path=str(out / (name + "-print.png")))
                px = 96 / 25.4
                proof.screenshot(path=str(out / (name + "-plinth.png")),
                                 clip={"x": 14*px, "y": 117*px, "width": 120*px, "height": 72*px})
                checks.append(name + " rendered adhesive pads, seam orientation and numbered plinth")
            version = browser.version
            browser.close()
        assert not errors, errors
        if shutil.which("pdftoppm"):
            for name in ("rising", "full", "ebbing"):
                subprocess.run(["pdftoppm", "-f", "1", "-l", "1", "-scale-to", "1200",
                                "-png", "-singlefile", str(ROOT / "patterns" / (name + ".pdf")),
                                str(out / (name + "-delivered-pdf"))], check=True)
            shutil.copyfile(out / "rising-delivered-pdf.png", out / "delivered-pdf.png")
            checks.append("rasterised all three delivered PDFs with Poppler")
        snapshots = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                     for p in out.iterdir() if p.suffix in (".png", ".pdf")}
        report = {"browser": version, "checks": checks, "artifacts_sha256": snapshots,
                  "page_errors": errors, "physical_test": "not performed"}
        (out / "browser.json").write_text(json.dumps(report, indent=2) + "\n")
        print(json.dumps(report, indent=2))
    finally:
        server.shutdown()
        server.server_close()


if __name__ == "__main__":
    main()
