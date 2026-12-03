"""Exercise the same workbook in two real Chromium tabs and the download boundary."""
from argparse import ArgumentParser
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from tempfile import TemporaryDirectory
from playwright.sync_api import sync_playwright, expect

parser = ArgumentParser()
parser.add_argument("--artifacts", type=Path)
parser.add_argument("--chromium", default="/usr/bin/chromium")
args = parser.parse_args()
base = Path(__file__).resolve().parents[1]

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

def sign(page, code):
    page.locator(f"#roster [data-id={code}]").click()
    page.locator("#sign").click()
    page.get_by_label("回签依据").fill("双页回归 · 构造会议记录")
    page.locator("form button[type=submit]").click()

with ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(base))) as server, TemporaryDirectory() as temp, sync_playwright() as pw:
    Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}/"
    out = args.artifacts or Path(temp)
    out.mkdir(parents=True, exist_ok=True)
    browser = pw.chromium.launch(executable_path=args.chromium, args=["--no-sandbox"])
    context = browser.new_context(viewport={"width":1280, "height":900})
    # Isolate click-time freshness from asynchronous storage-event delivery.
    context.add_init_script("window.addEventListener('storage',e=>{if(window.holdEvents)e.stopImmediatePropagation()},true)")
    a, b = context.new_page(), context.new_page()
    a.goto(url)
    sign(a, "LC-A")
    sign(a, "TY")
    a.reload()
    b.goto(url)
    a.locator("#export").click()
    a.get_by_label("按角色").check()
    expect(a.locator("#final")).to_be_enabled()
    b.locator("input[value=validation]").check()
    expect(b.locator("#progress")).to_contain_text("3 / 4")
    print("Other tab after Validation:", b.locator("#progress").inner_text(), flush=True)
    expect(a.locator("#final")).to_be_disabled(timeout=2500)
    expect(a.locator("#preview")).to_contain_text("Validation: 林澈 [LC-A]")
    expect(a.locator("#evidence")).to_be_disabled()
    expect(a.locator("#preview")).to_contain_text("DRAFT")
    expect(a.get_by_label("按角色")).to_be_checked()
    a.screenshot(path=out/"cross-tab-draft.png")
    print("Open role-ordered preview: disabled final, DRAFT, Validation, preserved ordering.")
    a.reload()
    a.locator("#export").click()
    expect(a.locator("#preview")).to_contain_text("林澈 [LC-A]: Investigation, Methodology, Validation")
    expect(a.locator("#final")).to_be_disabled()
    sign(b, "LC-A")
    expect(a.locator("#final")).to_be_enabled()
    a.evaluate("window.holdEvents = true")
    b.locator("input[value=validation]").uncheck()
    downloads = []
    a.on("download", lambda d: downloads.append(d.suggested_filename))
    expect(a.locator("#final")).to_be_enabled()
    a.locator("#final").click()
    expect(a.locator("#final")).to_be_disabled()
    expect(a.locator("#evidence")).to_be_disabled()
    expect(a.locator("#preview")).to_contain_text("DRAFT")
    assert "Validation" not in a.locator("#preview").inner_text() and not downloads
    print("Event withheld: stale final click downloaded 0 files; preview refreshed.")
    a.locator("#dismiss").click()
    sign(b, "LC-A")
    a.locator("#export").click()
    expect(a.locator("#final")).to_be_enabled()
    # A completely re-signed revision still needs to be seen before release.
    b.locator("input[value=validation]").check()
    sign(b, "LC-A")
    a.locator("#final").click()
    assert not downloads
    expect(a.locator("#preview")).to_contain_text("Validation")
    expect(a.locator("#final")).to_be_enabled()
    print("Event withheld with 4/4 in both revisions: first click updated preview, 0 downloads; another click releases reviewed text.")
    with a.expect_download() as final:
        a.locator("#final").click()
    final.value.save_as(out/"cross-tab-final.txt")
    assert "DRAFT" not in (out/"cross-tab-final.txt").read_text()
    assert "Validation" in (out/"cross-tab-final.txt").read_text()
    a.reload()
    expect(a.locator("#progress")).to_contain_text("4 / 4")
    expect(a.locator("#editor .history")).to_contain_text("回签历史（5）")
    print("Reopened stale tab refreshed before export; new signed text downloaded; 4/4 after reload; LC-A retains 5 events.")
    browser.close()
