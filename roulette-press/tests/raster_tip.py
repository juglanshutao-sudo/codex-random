"""Verify that Chromium paints the growing curve at its visible pen.

Run python3 tests/raster_tip.py against the built index.html. Requires
Playwright, Pillow and Chromium (system or `python3 -m playwright install chromium`).
"""

import math
import shutil
from io import BytesIO
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright


ENTRY = Path(__file__).resolve().parents[1] / "index.html"
DPR = 4
TOLERANCE = 0.75  # Pixels in the 600 × 600 SVG viewBox.
CASES = [
    ("inside", 60, 12, 73, 23, 457),
    ("outside", 84, 60, 98, 0, 567),  # First layer of Jade Whorl.
    ("outside", 96, 95, 100, 23, 567),
]


def scrub_sheet(app, case):
    return app.evaluate("""([mode, fixed, rolling, hole, rotation, progress]) => {
        const get = id => document.getElementById(id);
        const set = (id, value, event) => {
            get(id).value = value;
            get(id).dispatchEvent(new Event(event));
        };
        while (!get('remove-layer').disabled) get('remove-layer').click();
        get(mode === 'inside' ? 'mode-in' : 'mode-out').click();
        set('fixed', fixed, 'change');
        for (const [id, value] of Object.entries({rolling, hole, rotation, scale: 100})) {
            set(id, value, 'input');
            get(id).dispatchEvent(new Event('change'));
        }
        if (!get('guides').checked) get('guides').click();
        set('progress', progress, 'input');
        const pen = get('sheet').querySelector('[data-guide-part="pen"]');
        return [pen.cx.baseVal.value, pen.cy.baseVal.value, get('sheet').innerHTML];
    }""", case)


def measure_cap(proof, x, y, svg):
    # Keep the application's rendered SVG and isolate its ink on a native-size sheet.
    proof.set_content("<style>body{margin:0} #mechanism-overlay{visibility:hidden}</style>" + svg)
    box = {"x": math.floor(x) - 3, "y": math.floor(y) - 3, "width": 7, "height": 7}

    def pixels():
        return Image.open(BytesIO(proof.screenshot(clip=box))).convert("L")

    rounded = pixels()
    proof.locator("[data-curve-index]").evaluate("p => p.style.strokeLinecap = 'butt'")
    flat = pixels()
    # A round cap adds a semicircle past the endpoint. Compare actual pixels
    # around the pen so that a distant dash endpoint or crossing stroke cannot pass.
    weight = moment_x = moment_y = 0
    for i in range(flat.width):
        for j in range(flat.height):
            dx = box["x"] + (i + 0.5) / DPR - x
            dy = box["y"] + (j + 0.5) / DPR - y
            ink = flat.getpixel((i, j)) - rounded.getpixel((i, j))
            if math.hypot(dx, dy) <= 2 and ink > 4:
                weight += ink
                moment_x += dx * ink
                moment_y += dy * ink
    assert weight >= 80, f"No distinct ink cap at guide ({x:.2f}, {y:.2f})"
    return math.hypot(moment_x, moment_y) / weight


def main():
    with sync_playwright() as driver:
        browser = driver.chromium.launch(executable_path=shutil.which("chromium"))
        context = browser.new_context(viewport={"width": 600, "height": 600},
                                      device_scale_factor=DPR, offline=True)
        app, proof = context.new_page(), context.new_page()
        app.set_content(ENTRY.read_text(encoding="utf-8"))
        for case in CASES:
            mode, fixed, rolling, _, _, progress = case
            error = measure_cap(proof, *scrub_sheet(app, case))
            label = f"{mode} {fixed}/{rolling} at {progress / 10:g}%"
            assert error <= TOLERANCE, f"{label}: cap center is {error:.3f} sheet px from pen"
            print(f"{label}: {error:.3f} sheet px (limit {TOLERANCE:g} px)")
        browser.close()


if __name__ == "__main__":
    main()
