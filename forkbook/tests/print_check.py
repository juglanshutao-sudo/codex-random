"""Verify the printed geometry and branching instructions of the standalone forkbook."""

import argparse
import json
import os
from pathlib import Path
import re
from shutil import which

import pymupdf
from playwright.sync_api import sync_playwright


INDEX = Path(__file__).resolve().parents[1] / "index.html"
# Independent of the editor's imposition table. View the printed side.
EXPECTED = ((5, 4, 3, 2), (6, 7, 8, 1))
# Short, distinctive titles keep the PDF test independent of installed CJK fonts.
TITLES = ("QA", "QB", "QC", "QD", "QE", "QF", "QG", "QH")


def render_pdf(page):
    page.evaluate("document.fonts.ready")
    return page.pdf(prefer_css_page_size=True, print_background=True)


def check_sheet_size(doc):
    assert len(doc) == 1, f"Expected one sheet, got {len(doc)} PDF pages"
    w, h = doc[0].rect.width, doc[0].rect.height
    # Chromium rounds paper dimensions to device pixels before emitting PDF points.
    assert abs(w - 297 * 72 / 25.4) < 1.5 and abs(h - 210 * 72 / 25.4) < 1.5, (
        f"Expected landscape A4, got {w:.2f} × {h:.2f} pt"
    )
    return w, h


def read_lines(page, clip=None):
    blocks = page.get_text("dict", clip=clip, flags=pymupdf.TEXTFLAGS_TEXT)["blocks"]
    return [line for block in blocks for line in block.get("lines", [])]


def line_text(line):
    return "".join(span["text"] for span in line["spans"]).strip()


def check_routes(page, rect, row, number, choices):
    """Read each footer column in the panel's folded, upright coordinates."""
    middle = (rect.x0 + rect.x1) / 2
    halves = [pymupdf.Rect(rect.x0, rect.y0, middle, rect.y1),
              pymupdf.Rect(middle, rect.y0, rect.x1, rect.y1)]
    if row == 0:
        halves.reverse()
    endings = 0
    for index, half in enumerate(halves):
        lines = read_lines(page, half)
        # Upright text reads downward. In an inverted panel the next line is above.
        lines.sort(key=lambda line: line["bbox"][1], reverse=(row == 0))
        compact = ["".join(line_text(line).split()) for line in lines]
        endings += compact.count("故事结局")
        targets = [(i, text) for i, text in enumerate(compact)
                   if re.fullmatch(r"转\d+页", text)]
        where = f"Page {number}, choice column {index + 1}"
        if index >= len(choices):
            assert not targets, f"{where} printed unexpected destinations {targets}"
            continue
        choice = choices[index]
        target = f"转{choice['to']:02d}页"
        assert len(targets) == 1 and targets[0][1] == target, (
            f"{where} expected {target!r}, found {targets}"
        )
        target_line = targets[0][0]
        label = "".join(choice["label"].split())
        # Labels can wrap. Read the contiguous lines directly above the destination.
        start = target_line
        while start and len("".join(compact[start:target_line])) < len(label):
            start -= 1
        printed_label = "".join(compact[start:target_line])
        assert printed_label == label, f"{where} expected {label!r}, found {printed_label!r}"
        for line in lines[start:target_line + 1]:
            dx, dy = line["dir"]
            assert abs(dx - (-1 if row == 0 else 1)) < 0.01 and abs(dy) < 0.01, (
                f"{where} printed {line_text(line)!r} in the wrong direction"
            )
    assert endings == int(not choices), (
        f"Page {number} printed {endings} ending marks for {len(choices)} choices"
    )


def check_pdf(contents, pages, check_titles):
    with pymupdf.open(stream=contents, filetype="pdf") as doc:
        w, h = check_sheet_size(doc)
        occurrences = {title: [] for title in TITLES}
        for line in read_lines(doc[0]):
            text = line_text(line)
            if text in occurrences:
                occurrences[text].append(line)

        for row, numbers in enumerate(EXPECTED):
            for col, number in enumerate(numbers):
                cell = pymupdf.Rect(w * col / 4, h * row / 2,
                                    w * (col + 1) / 4, h * (row + 1) / 2)
                check_routes(doc[0], cell, row, number, pages[number - 1]["choices"])
                if not check_titles:
                    continue
                title = TITLES[number - 1]
                hits = occurrences[title]
                assert len(hits) == 1, (
                    f"Page {number} title {title!r} found {len(hits)} times in PDF"
                )
                x0, y0, x1, y1 = hits[0]["bbox"]
                assert (w * col / 4 <= x0 < x1 <= w * (col + 1) / 4 and
                        h * row / 2 <= y0 < y1 <= h * (row + 1) / 2), (
                    f"Page {number} in wrong cell: title bounds "
                    f"({x0:.1f}, {y0:.1f}, {x1:.1f}, {y1:.1f}), "
                    f"expected row {row + 1}, column {col + 1}"
                )
                dx, dy = hits[0]["dir"]
                expected_dx = -1 if row == 0 else 1
                assert abs(dx - expected_dx) < 0.01 and abs(dy) < 0.01, (
                    f"Page {number} title direction ({dx:.2f}, {dy:.2f}); "
                    f"expected ({expected_dx}, 0)"
                )
        return w, h


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--html", type=Path, default=INDEX)
    parser.add_argument("--localhost", action="store_true",
                        help="Use a simulated localhost response for browsers that block file URLs")
    parser.add_argument("--sample-pdf", type=Path,
                        help="Save the untouched example separately from the test copy")
    args = parser.parse_args()
    source = args.html.resolve(strict=True)
    executable = (os.getenv("CHROMIUM_PATH") or which("chromium") or
                  which("chromium-browser") or which("google-chrome"))
    with sync_playwright() as driver:
        with driver.chromium.launch(executable_path=executable) as browser:
            version = browser.version
            page = browser.new_page()
            url = "http://127.0.0.1/index.html" if args.localhost else source.as_uri()
            def local_only(route):
                if args.localhost and route.request.url == url:
                    route.fulfill(path=source, content_type="text/html; charset=utf-8")
                else:
                    route.abort()
            page.route(re.compile(r"^https?://"), local_only)
            page.goto(url)
            story = page.evaluate("FoldModel.fresh().pages")
            sample = render_pdf(page) if args.sample_pdf else None
            first_choice = story[0]["choices"][0]
            reader = page.locator("#reader")
            reader.get_by_role("button", name=re.compile(re.escape(first_choice["label"]))).click()
            destination = story[first_choice["to"] - 1]["title"]
            assert reader.locator("h2").inner_text() == destination, (
                f"The first reader choice should open {destination!r}"
            )
            page.locator("#singleBtn").click()
            thumbs = page.locator("#thumbs button")
            thumbs.first.wait_for()
            assert thumbs.count() == 8, f"Expected eight book pages, got {thumbs.count()}"
            for index, title in enumerate(TITLES):
                thumbs.nth(index).click()
                page.locator("#titleInput").fill(title)

            # A changed label and destination catch sheets rebuilt from sample text.
            thumbs.first.click()
            label_input = page.locator('[data-branch-label="0"]')
            label_input.fill("New fork")
            label_input.press("Enter")
            new_target = 8 if first_choice["to"] != 8 else 7
            page.locator('[data-branch-target="0"]').select_option(str(new_target))
            with page.expect_download() as download:
                page.locator("#exportBtn").click()
            edited_story = json.loads(download.value.path().read_text(encoding="utf-8"))["pages"]
            assert edited_story[0]["choices"][0] == {"label": "New fork", "to": new_target}

            # Printing fires beforeprint, the point when the editor builds its sheet.
            printed = render_pdf(page)
            folios = page.locator("#printSheet .folio .folio__title").all_text_contents()
            assert len(folios) == 8, f"Expected eight print panels, got {len(folios)}"
            for number, panel_text in zip((*EXPECTED[0], *EXPECTED[1]), folios):
                assert TITLES[number - 1] == panel_text, (
                    f"Print DOM expected page {number}, found {panel_text!r}"
                )
            w, h = check_pdf(printed, edited_story, check_titles=True)

    if sample is not None:
        check_pdf(sample, story, check_titles=False)
        args.sample_pdf.write_bytes(sample)
    origin = "intercepted localhost" if args.localhost else "file://"
    print(f"Chromium {version} ({origin}): 1 landscape A4 sheet ({w:.1f} × {h:.1f} pt).")
    print("Verified eight PDF title bounds and baselines: 5 4 3 2 at 180°, 6 7 8 1 at 0°.")
    print(f"Verified {sum(len(p['choices']) for p in story)} printed choice labels and "
          f"destinations, plus {sum(not p['choices'] for p in story)} ending marks.")


if __name__ == "__main__":
    main()
