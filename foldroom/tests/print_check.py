"""Print the offline Foldroom app and verify the physical A4 imposition."""

import argparse
import base64
import io
import math
import shutil
import sys
import tempfile
from pathlib import Path

import fitz
from PIL import Image, ImageChops, ImageFilter, ImageStat
from playwright.sync_api import Error as BrowserError
from playwright.sync_api import sync_playwright


ENTRY = Path(__file__).resolve().parents[1] / "index.html"
# Follow the folded strip from the cover in the lower-right corner.
EXPECTED_CELLS = [(5, 180), (4, 180), (3, 180), (2, 180),
                  (6, 0), (7, 0), (8, 0), (1, 0)]


def capture(pdf_path, local_http, edit_cover=False):
    if not ENTRY.is_file():
        raise ValueError(f"Missing {ENTRY}. Build the offline app with python3 build.py.")
    chromium = shutil.which("chromium") or shutil.which("chromium-browser")
    if not chromium:
        raise ValueError("Install Chromium and make chromium available on PATH.")

    logical = []
    descriptions = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=chromium)
        context = browser.new_context(offline=True, viewport={"width": 1440, "height": 1000})
        page = context.new_page()
        page.set_default_timeout(8000)
        url = ENTRY.as_uri()
        if local_http:
            url = "http://localhost/foldroom/index.html"
            context.route(url, lambda route: route.fulfill(path=ENTRY, content_type="text/html; charset=utf-8"))
        print(f"Opening {url} with network access disabled.", flush=True)
        page.goto(url, wait_until="load")
        if edit_cover:
            page.locator("#title").fill("清晨的回信")
            page.locator("#body").fill("这封信从编辑台一直来到纸上。")
            page.locator("#motif").select_option("seed")
            page.locator('input[value="ivory"]').check()
        for number in range(1, 9):
            if number > 1:
                page.locator("#next").click()
            # Let navigation, layout, and canvas painting finish before reading pixels.
            page.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")
            title = page.locator("#title").input_value()
            body = page.locator("#body").input_value()
            descriptions.append(f"第 {number} 页。{title}。{body}")
            encoded = page.locator("#stage-page").evaluate("canvas => canvas.toDataURL('image/png')")
            source = Image.open(io.BytesIO(base64.b64decode(encoded.split(",", 1)[1]))).convert("RGBA")
            paper = Image.new("RGBA", source.size, "white")
            logical.append(Image.alpha_composite(paper, source).convert("RGB"))
        page.pdf(path=pdf_path, prefer_css_page_size=True, print_background=True, tagged=True)
        browser.close()
    return logical, descriptions


def comparison_image(image):
    # Bring screen and printer antialiasing to the same scale. Trim only edges,
    # where fold guides and a one-pixel rounding difference may be visible.
    reduced = image.resize((144, 204), Image.Resampling.LANCZOS)
    return reduced.filter(ImageFilter.GaussianBlur(0.7)).crop((4, 5, 140, 199))


def pixel_error(actual, expected):
    difference = ImageStat.Stat(ImageChops.difference(actual, expected))
    return math.sqrt(sum(channel ** 2 for channel in difference.rms) / 3)


def verify(pdf_path, logical, descriptions):
    with fitz.open(pdf_path) as document:
        if len(document) != 1:
            raise ValueError(f"Expected one A4 sheet. Chromium printed {len(document)} pages.")
        figures = [
            document.xref_get_key(ref, "Alt")[1]
            for ref in range(1, document.xref_length())
            if document.xref_get_key(ref, "S") == ("name", "/Figure")
        ]
        if sorted(figures) != sorted(descriptions):
            raise ValueError("The printed PDF is missing a page description or contains outdated text.")
        page = document[0]
        width_mm = page.rect.width * 25.4 / 72
        height_mm = page.rect.height * 25.4 / 72
        if abs(width_mm - 297) > 0.5 or abs(height_mm - 210) > 0.5:
            raise ValueError(f"Expected landscape A4 (297 × 210 mm), got {width_mm:.2f} × {height_mm:.2f} mm.")
        pixmap = page.get_pixmap(matrix=fitz.Matrix(2, 2), colorspace=fitz.csRGB, alpha=False)
        sheet = Image.frombytes("RGB", (pixmap.width, pixmap.height), pixmap.samples)
    print(f"PDF: one sheet, {width_mm:.2f} × {height_mm:.2f} mm")

    references = {}
    for number, upright in enumerate(logical, start=1):
        references[number, 0] = comparison_image(upright)
        references[number, 180] = comparison_image(upright.transpose(Image.Transpose.ROTATE_180))

    failures = []
    for index, expected in enumerate(EXPECTED_CELLS):
        row, col = divmod(index, 4)
        bounds = (round(col * sheet.width / 4), round(row * sheet.height / 2),
                  round((col + 1) * sheet.width / 4), round((row + 1) * sheet.height / 2))
        printed = comparison_image(sheet.crop(bounds))
        errors = {key: pixel_error(printed, ref) for key, ref in references.items()}
        score = errors[expected]
        closest_other = min((key for key in errors if key != expected), key=errors.get)
        other_score = errors[closest_other]
        position = f"row {row + 1}, column {col + 1}"
        print(f"{position}: page {expected[0]} at {expected[1]}°, RGB RMS error {score:.2f}/255"
              f" (nearest alternative {other_score:.2f})")
        if score > 14 or score + 1 >= other_score:
            failures.append(
                f"{position}: expected page {expected[0]} at {expected[1]}° (error {score:.2f}). "
                f"Nearest alternative is page {closest_other[0]} at {closest_other[1]}° "
                f"(error {other_score:.2f}). Check print order, transforms, sizing, and margins."
            )
    if failures:
        raise ValueError("\n".join(failures))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="Save a copy of the verified PDF here.")
    parser.add_argument("--local-http", action="store_true",
                        help="Use the on-disk file at an intercepted localhost URL when Chromium blocks file://.")
    args = parser.parse_args()
    try:
        with tempfile.TemporaryDirectory() as folder:
            pdf_path = Path(folder, "foldroom.pdf")
            logical, descriptions = capture(pdf_path, args.local_http)
            verify(pdf_path, logical, descriptions)
            edited_path = Path(folder, "edited.pdf")
            edited, descriptions = capture(edited_path, args.local_http, edit_cover=True)
            if pixel_error(comparison_image(edited[0]), comparison_image(logical[0])) < 15:
                raise ValueError("Editing the cover did not materially change the printed image.")
            verify(edited_path, edited, descriptions)
            print("Verified all eight figure descriptions in the sample and the edited PDF.")
            if args.output:
                shutil.copyfile(pdf_path, args.output)
                print(f"Saved {args.output}")
    except (ValueError, OSError, BrowserError) as error:
        sys.exit(f"Print check failed: {error}")


if __name__ == "__main__":
    main()
