"""Exercise the packaged, standalone HTML in Chromium. Run from any directory.

python tests/browser.py [--html index.html] [--evidence evidence]
Requires Playwright for Python, Chromium, Pillow, and PyMuPDF.
"""

import argparse
import io
import os
import re
import shutil
import tempfile
import threading
import xml.etree.ElementTree as ET
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

import fitz
from PIL import Image
from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[1]
NAMES = {"crab": "岸蟹", "limpet": "笠贝", "jelly": "水母", "star": "海星",
         "anemone": "海葵", "kelp": "海带"}
# Independent observations of the six plates. Do not query the app's answer key.
YES = {
    "appendages": {"crab", "jelly", "anemone"}, "dome": {"limpet", "jelly"},
    "shell": {"crab", "limpet"}, "arms": {"star"}, "claws": {"crab"},
    "blades": {"kelp"}, "crown": {"anemone"}, "threads": {"jelly"},
}
ALL = set(NAMES)
SVG = "{http://www.w3.org/2000/svg}"


@contextmanager
def serve_single_file(html):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path != "/index.html":
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(html)))
            self.end_headers()
            self.wfile.write(html)

        def log_message(self, *args):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}/index.html"
        finally:
            server.shutdown()
            thread.join()


def watch_requests(context, entry_url):
    unexpected = []
    loaded = False

    def route_request(route):
        nonlocal loaded
        url = route.request.url
        if url == entry_url and not loaded and route.request.is_navigation_request():
            loaded = True
            route.continue_()
        elif urlsplit(url).scheme in ("http", "https"):
            unexpected.append(url)
            route.abort()
        else:
            route.continue_()

    context.route("**/*", route_request)
    return unexpected


def candidates(page, expected):
    rows = page.locator(".candidate-list .candidate:not(.out)").all_text_contents()
    active = {key for key, name in NAMES.items() if any(name in row for row in rows)}
    assert len(rows) == len(active) and active == expected, (rows, expected)
    count = page.locator("#remaining").inner_text()
    assert int(re.search(r"\d+", count).group()) == len(expected), (count, expected)


def result(page):
    return page.locator("#decision").get_attribute("data-result")


def specimen(page):
    plate = page.locator("#specimen")
    assert plate.locator("svg").count() == 1
    key = plate.get_attribute("data-specimen")
    assert key in NAMES, key
    return key


def solve(page, answer_for, undo=False, prefix=(), trace=None):
    expected = ALL.copy()
    asked = set()
    for trait, yes in prefix:
        expected = expected & YES[trait] if yes else expected - YES[trait]
        asked.add(trait)
    while result(page) == "asking":
        candidates(page, expected)
        question = page.locator("#question")
        trait = question.get_attribute("data-trait")
        original_question = question.inner_text()
        assert trait in YES and trait not in asked, (trait, asked, original_question)
        assert original_question.strip() and page.locator("#hint").inner_text().strip()
        yes = answer_for in YES[trait]
        following = expected & YES[trait] if yes else expected - YES[trait]
        assert following and following < expected
        answer = page.locator("#yes" if yes else "#no")
        answer.click()
        candidates(page, following)
        assert page.locator("#trail li").count() == len(asked) + 1
        if undo:
            page.locator("#back").click()
            candidates(page, expected)
            assert question.inner_text() == original_question and result(page) == "asking"
            assert question.get_attribute("data-trait") == trait
            assert page.locator("#trail li").count() == len(asked)
            answer.click()
        asked.add(trait)
        if trace is not None:
            trace.append((trait, yes))
        expected = following
    candidates(page, expected)
    assert not page.locator("#yes").is_visible() and not page.locator("#no").is_visible()
    return expected


def assert_fits(page):
    width, viewport = page.evaluate("() => [document.documentElement.scrollWidth, innerWidth]")
    assert width <= viewport + 1, (width, viewport)


def capture(page, path):
    assert_fits(page)
    with Image.open(io.BytesIO(page.screenshot(full_page=True, animations="disabled"))) as shot:
        shot.convert("RGB").save(path, "WEBP", quality=88, method=6)


def text_nodes(root):
    return ["".join(node.itertext()).strip() for node in root.iter(SVG + "text")]


def chart(page):
    return ET.fromstring(page.locator("#chart > svg").evaluate("el => el.outerHTML"))


def check_chart(page, groups):
    nodes = chart(page).findall(".//*[@data-result]")
    leaves = {frozenset(node.get("data-result").split()) for node in nodes}
    assert leaves == {frozenset(group) for group in groups}, leaves


def export_svg(page, directory):
    with page.expect_download() as download_info:
        page.locator("#export").click()
    download = download_info.value
    assert download.suggested_filename.lower().endswith(".svg")
    path = directory / "download.svg"
    download.save_as(path)
    root = ET.parse(path).getroot()
    assert root.tag == SVG + "svg"
    assert root.get("width") == "297mm" and root.get("height") == "210mm"
    assert text_nodes(root) == text_nodes(chart(page)), "export differs from displayed key"
    for element in root.iter():
        for key, value in element.attrib.items():
            if key.endswith("href"):
                assert value.startswith(("#", "data:")), value
    return text_nodes(root)


def print_pdf(page, path):
    # Exercise the native print entry point, then capture its print media using
    # Chromium's PDF compositor. Both paths dispatch beforeprint/afterprint.
    if not page.evaluate("() => 'printCalls' in window"):
        page.evaluate("""() => {
            const originalPrint = window.print.bind(window);
            window.printCalls = 0;
            window.print = () => { window.printCalls++; return originalPrint(); };
        }""")
    previous = page.evaluate("window.printCalls")
    page.locator("#print").click()
    assert page.evaluate("window.printCalls") == previous + 1
    page.emulate_media(media="print")
    assert page.locator("#print-sheet > svg").is_visible()
    assert not page.locator(".mast").is_visible()
    content = page.pdf(prefer_css_page_size=True, print_background=True, path=path)
    page.emulate_media(media="screen")
    with fitz.open(stream=content, filetype="pdf") as pdf:
        assert len(pdf) == 1, f"expected one A4 page, got {len(pdf)}"
        sheet = pdf[0]
        assert abs(sheet.rect.width - 841.89) < 2 and abs(sheet.rect.height - 595.28) < 2
        body = "".join(sheet.get_text().split())
        assert all(name in body for name in NAMES.values()), body
        assert "下一件标本" not in body and "打印图谱" not in body
        return body


def mode(page, name):
    page.locator(f"#{name}-tab").click()
    assert page.locator(f"#{name}").is_visible()
    assert page.locator(f"#{name}-tab").get_attribute("aria-pressed") == "true"
    assert_fits(page)


def field_tests(page):
    visited = set()
    for _ in NAMES:
        key = specimen(page)
        assert key not in visited, f"{key} repeated before the six-plate deck ended"
        visited.add(key)
        assert page.locator("#back").is_disabled()
        assert solve(page, key, undo=True) == {key} and result(page) == "correct"
        assert NAMES[key] in page.locator("#decision").inner_text()
        page.locator("#next").click()
    assert visited == ALL
    actual = specimen(page)
    first_trait = page.locator("#question").get_attribute("data-trait")
    other = next(key for key in NAMES if key != actual
                 and (key in YES[first_trait]) == (actual in YES[first_trait]))
    trace = []
    assert solve(page, other, trace=trace) == {other} and result(page) == "incorrect"
    message = page.locator("#decision").inner_text()
    assert NAMES[actual] in message and NAMES[other] in message, message
    mismatch = next(i for i, (trait, yes) in enumerate(trace) if (actual in YES[trait]) != yes)
    assert mismatch >= 1 and f"第 {mismatch + 1} 条记录" in message
    page.locator("#trail button").nth(mismatch).click()
    assert page.locator("#trail li").count() == mismatch
    assert page.locator("#question").get_attribute("data-trait") == trace[mismatch][0]
    assert solve(page, actual, prefix=trace[:mismatch]) == {actual} and result(page) == "correct"
    page.locator("#next").click()


def trait_tests(page, evidence, temp):
    root_trait = page.locator("#question").get_attribute("data-trait")
    mode(page, "tree")
    options = page.locator("#trait-options button[data-trait]")
    ids = options.evaluate_all("els => els.map(el => el.dataset.trait)")
    assert set(ids) == set(YES) and len(ids) == len(YES)
    check_chart(page, [{key} for key in NAMES])
    full = export_svg(page, temp)
    if evidence:
        capture(page, evidence / "chart.webp")
    page.locator(".branch-list summary").click()
    assert page.locator("#branches").is_visible() and page.locator("#branches li").count() == 5
    page.locator(".branch-list summary").click()
    full_print = print_pdf(page, (evidence or temp) / "key-a4.pdf")
    def toggle(key):
        return page.locator(f'#trait-options button[data-trait="{key}"]')

    toggle(root_trait).click()
    assert text_nodes(chart(page)) != full
    mode(page, "field")
    assert page.locator("#question").get_attribute("data-trait") != root_trait
    assert result(page) == "asking"
    mode(page, "tree")
    for key in ids:
        button = toggle(key)
        if (button.get_attribute("aria-pressed") == "true") != (key == "dome"):
            button.click()
    partial = export_svg(page, temp)
    assert partial != full
    check_chart(page, [YES["dome"], ALL - YES["dome"]])
    assert print_pdf(page, temp / "one-cue.pdf") != full_print
    # Both branches of this one-question key have an ambiguous terminal.
    mode(page, "field")
    assert page.locator("#question").get_attribute("data-trait") == "dome"
    for expected in (YES["dome"], ALL - YES["dome"]):
        for _ in NAMES:
            if specimen(page) in expected:
                break
            page.locator("#next").click()
        assert specimen(page) in expected
        assert solve(page, specimen(page)) == expected and result(page) == "ambiguous"
        assert page.locator("#hint").inner_text().strip()
        page.locator("#back").click()
    mode(page, "tree")
    toggle("dome").click()
    assert text_nodes(chart(page)) != partial
    check_chart(page, [ALL])
    mode(page, "field")
    assert result(page) == "ambiguous" and page.locator("#back").is_disabled()
    assert not page.locator("#yes").is_visible() and not page.locator("#no").is_visible()
    candidates(page, ALL)
    mode(page, "tree")
    page.locator("#only-dome").click()
    assert text_nodes(chart(page)) == partial
    page.locator("#all").click()
    assert text_nodes(chart(page)) == full
    assert options.evaluate_all("els => els.every(el => el.getAttribute('aria-pressed') === 'true')")
    mode(page, "field")
    assert result(page) == "asking" and page.locator("#question").get_attribute("data-trait") == root_trait
    assert solve(page, specimen(page)) == {specimen(page)} and result(page) == "correct"


def run(html, evidence):
    if evidence:
        evidence.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as directory, serve_single_file(html.read_bytes()) as url, sync_playwright() as p:
        temp = Path(directory)
        chrome = os.getenv("CHROMIUM") or shutil.which("chromium") or shutil.which("google-chrome")
        browser = p.chromium.launch(executable_path=chrome)
        errors = []
        desktop = browser.new_context(viewport={"width": 1440, "height": 960}, service_workers="block")
        requests = watch_requests(desktop, url)
        page = desktop.new_page()
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(url, wait_until="networkidle")
        desktop.set_offline(True)
        assert not page.evaluate("navigator.onLine")
        if evidence:
            capture(page, evidence / "desktop.webp")
        field_tests(page)
        trait_tests(page, evidence, temp)
        desktop.close()

        mobile = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True,
                                     has_touch=True, service_workers="block")
        mobile_requests = watch_requests(mobile, url)
        page = mobile.new_page()
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(url, wait_until="networkidle")
        mobile.set_offline(True)
        assert not page.evaluate("navigator.onLine")
        candidates(page, ALL)
        assert_fits(page)
        if evidence:
            capture(page, evidence / "mobile.webp")
        assert solve(page, specimen(page)) == {specimen(page)}
        mode(page, "tree")
        assert page.locator("#chart > svg").is_visible()
        mobile.close()
        browser.close()
        assert not requests and not mobile_requests, requests + mobile_requests
        assert not errors, errors
    print("PASS: six plates, both answer routes, undo, eight toggles, ambiguous leaves, "
          "SVG downloads, one-page A4 PDFs, desktop and mobile offline, zero external requests.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--html", type=Path, default=ROOT / "index.html")
    parser.add_argument("--evidence", type=Path)
    args = parser.parse_args()
    run(args.html.resolve(), args.evidence.resolve() if args.evidence else None)
