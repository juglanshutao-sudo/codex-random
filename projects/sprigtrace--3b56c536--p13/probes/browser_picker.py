"""Optional interaction check. Requires Chromium and Playwright for Python."""
import argparse
import json
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
import os
from pathlib import Path
import shutil
import subprocess
import sys
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--screens", type=Path, help="directory for desktop and phone browser screenshots")
    args = parser.parse_args()
    if args.screens:
        args.screens.mkdir(exist_ok=True, parents=True)
    observations = []
    handler = partial(SimpleHTTPRequestHandler, directory=ROOT/"examples")
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server, sync_playwright() as p:
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        browser = p.chromium.launch(executable_path=os.environ.get("CHROMIUM") or shutil.which("chromium"),
                                    args=["--no-sandbox"], headless=True)
        for name, size, mobile in (("desktop", {"width":800,"height":700},False),
                                   ("mobile", {"width":390,"height":844},True),
                                   ("mobile-320", {"width":320,"height":640},True)):
            context = browser.new_context(viewport=size, has_touch=mobile, is_mobile=mobile, device_scale_factor=1,
                                          reduced_motion="reduce")
            page = context.new_page()
            page.goto(f"http://127.0.0.1:{server.server_port}/fen-plume.svg")
            ready = page.locator("#picker")
            assert ready.get_attribute("visibility") == "visible"
            # Derive the client coordinate from the actual selected stroke in the rendered SVG.
            midpoint = page.locator("#stroke-128").evaluate("""line => {
                const a = line.points[0], b = line.points[1];
                const pt = new DOMPoint((a.x+b.x)/2,(a.y+b.y)/2).matrixTransform(line.getScreenCTM());
                return [pt.x,pt.y];
            }""")
            if mobile:
                page.touchscreen.tap(*midpoint)
            else:
                page.mouse.click(*midpoint)
            label = page.locator("#pick-readout")
            command = label.text_content()
            assert command.startswith("--at ")
            hit = subprocess.check_output([sys.executable, str(ROOT/"sprigtrace.py"),
                       str(ROOT/"examples/fen-plume.sprig"), "-d", "4", *command.split()])
            picked = json.loads(hit)
            assert picked["selection"]["number"] == 128
            plate = page.locator("svg")
            box = plate.bounding_box()
            assert box["width"] <= size["width"]+1, box
            metrics = label.evaluate("""label => {
                const viewport = window.visualViewport;
                const rect = label.getBoundingClientRect();
                const plate = document.documentElement.getBoundingClientRect();
                const type = Number.parseFloat(getComputedStyle(label).fontSize);
                const scale = Math.hypot(label.getScreenCTM().a, label.getScreenCTM().b);
                return {
                    layoutWidth: innerWidth,
                    visiblePlateWidth: plate.width * viewport.scale,
                    visibleFontPx: type * scale * viewport.scale,
                    zoom: viewport.scale,
                    readoutInside: rect.left >= plate.left && rect.right <= plate.right &&
                                   rect.top >= plate.top && rect.bottom <= plate.bottom
                };
            }""")
            assert metrics["readoutInside"], metrics
            if mobile:
                assert abs(metrics["visiblePlateWidth"] - size["width"]) < 1, metrics
                assert metrics["layoutWidth"] == size["width"] and metrics["visibleFontPx"] >= 16, metrics
            if args.screens:
                page.screenshot(path=args.screens / f"picker-{name}.png")
            observations.append(dict(mode=name, viewport=size, plate=box, query=command,
                                     stroke=picked["selection"]["number"], line=picked["selection"]["site"],
                                     chromium=browser.version, typography=metrics))
            if not mobile:
                page.reload()
                page.keyboard.press("Tab")
                assert page.evaluate("document.activeElement === document.documentElement")
                page.keyboard.press("Shift+ArrowRight")
                assert label.text_content() == "--at 410.000 373.000"
                page.keyboard.press("ArrowUp")
                assert label.text_content() == "--at 410.000 372.000"
                observations[-1]["keyboard"] = label.text_content()
            context.close()
        browser.close()
        server.shutdown()
    print(json.dumps(observations,indent=2))


if __name__ == "__main__":
    main()
