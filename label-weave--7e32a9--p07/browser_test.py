from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from tempfile import TemporaryDirectory
from playwright.sync_api import sync_playwright, expect

root = Path(__file__).resolve().parent

class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_args):
        pass


with ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=root)) as server, \
        sync_playwright() as pw, TemporaryDirectory() as folder:
    Thread(target=server.serve_forever, daemon=True).start()
    address = f"http://127.0.0.1:{server.server_port}/"
    browser = pw.chromium.launch(executable_path="/usr/bin/chromium", args=["--no-sandbox"])
    for name, size in {"desktop": (1440, 1100), "mobile": (390, 844)}.items():
        page = browser.new_page(viewport=dict(zip(("width", "height"), size)), accept_downloads=True)
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(address)
        page.get_by_role("button", name="Load example").click()
        expect(page.get_by_text("radio-desk-labels.txt", exact=True)).to_be_visible()
        expect(page.get_by_role("button", name="Select label 2: garden gate")).to_be_visible()
        assert page.evaluate("document.documentElement.scrollWidth === innerWidth")
        page.screenshot(path=root / "evidence" / f"{name}.png", full_page=True, animations="disabled")
        page.get_by_role("button", name="Select label 2: garden gate").click()
        page.get_by_label("Destination tier").select_option("I1")
        page.get_by_role("button", name="Apply tier change").click()
        expect(page.get_by_role("alert")).to_contain_text("overlaps")
        assert page.get_by_role("alert").evaluate("e => e.previousElementSibling.id === 'apply'")
        page.get_by_label("Destination tier").select_option("I3")
        page.get_by_label("Tier name").fill('Words "detail"')
        page.get_by_role("button", name="Apply tier change").click()
        expect(page.get_by_role("status")).to_contain_text("Words")
        if name == "desktop":
            page.screenshot(path=root / "evidence" / "edited.png", full_page=True, animations="disabled")
        page.get_by_label("Grid end").fill("14")
        page.get_by_role("button", name="Set end").click()
        with page.expect_download() as tree:
            page.get_by_role("button", name="TextGrid", exact=True).click()
        initial = Path(tree.value.path()).read_bytes()
        assert b'Words ""detail""' in initial and b"xmax = 14" in initial
        tree.value.save_as(root / "evidence" / "example.TextGrid")
        with page.expect_download() as transfer:
            page.get_by_role("button", name="Save project").click()
        reopened = Path(folder) / "reopen.labelweave.json"
        transfer.value.save_as(reopened)
        page.reload()
        page.get_by_label("Open labels or project").set_input_files(reopened)
        with page.expect_download() as tree:
            page.get_by_role("button", name="TextGrid", exact=True).click()
        assert Path(tree.value.path()).read_bytes() == initial
        with page.expect_download() as report:
            page.get_by_role("button", name="Audit CSV").click()
        report.value.save_as(root / "evidence" / "example-audit.csv")
        assert b"4400" in Path(report.value.path()).read_bytes()
        page.get_by_label("Open labels or project").set_input_files({
            "name": "broken.txt", "mimeType": "text/plain", "buffer": b"9\t5\tBackward"
        })
        expect(page.get_by_role("alert")).to_contain_text("Line 1")
        expect(page.get_by_text("radio-desk-labels.txt", exact=True)).to_be_visible()
        assert not errors, errors
        page.close()
        print(f"{name} {size}: loaded, conflict rejected, reassigned, renamed, exported, reopened identically, malformed preserved state")
    browser.close()
