"""Replay the officer workflow and capture real Chromium states."""
import argparse
import csv
import io
import shutil
import tempfile
import threading
from pathlib import Path
from http.server import ThreadingHTTPServer
from playwright.sync_api import sync_playwright, expect
from yardstick import Handler, DEMO


def run(out):
    out.mkdir(parents=True, exist_ok=True)
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with sync_playwright() as pw, tempfile.TemporaryDirectory() as tmp:
            browser = pw.chromium.launch(executable_path=shutil.which("chromium"), args=["--no-sandbox"])
            for label, width, height in [("desktop", 1280, 880), ("mobile", 390, 844)]:
                page = browser.new_page(viewport={"width": width, "height": height}, reduced_motion="reduce")
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.goto(f"http://127.0.0.1:{server.server_port}")
                expect(page.locator("#summary")).to_contain_text("4 scored")
                page.get_by_role("button", name="Paper Gull").click()
                expect(page.locator("#receipt")).to_contain_text("1320 × 3/2 × 1000/1100 = 1800 s")
                page.screenshot(path=out / (label + "-receipt.png"))
                if label == "mobile":
                    page.evaluate("window.scrollTo(0,0)")
                    page.screenshot(path=out / "mobile-ledger.png")
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                page.get_by_text("Ordinary", exact=True).click()
                expect(page.locator("#summary")).to_contain_text("3 scored")
                page.locator("#order").select_option("held")
                page.get_by_role("button", name="East Wind").click()
                expect(page.locator("#receipt")).to_contain_text("Record 8")
                page.get_by_role("button", name="Edit race sheets").click()
                page.locator("#entries").fill("bad,header\n")
                page.get_by_role("button", name="Apply sheets").click()
                expect(page.locator("#edit-error")).to_contain_text("expected CSV header")
                page.get_by_label("Load Entries and local PN CSV").set_input_files(DEMO / "entries.csv")
                page.locator("#entries").fill((DEMO / "entries.csv").read_text().replace("Sea Glass,Blue,", "Sea Glass,Blue,1000"))
                page.get_by_role("button", name="Apply sheets").click()
                expect(page.locator("#editor")).not_to_be_visible()
                expect(page.locator("#race-label")).to_have_text("Local race sheets")
                page.get_by_text("Average lap", exact=True).click()
                expect(page.locator("#summary")).to_contain_text("5 scored")
                expect(page.locator("#policy-note")).to_contain_text("Common laps: 6")
                with page.expect_download() as event:
                    page.get_by_role("button", name="Export CSV").click()
                dest = Path(tmp) / "result.csv"
                event.value.save_as(dest)
                rows = list(csv.DictReader(io.StringIO(dest.read_text())))
                assert len(rows) == 8 and rows[0]["sail"] == "GBR 31" and rows[0]["place"] == "1"
                assert not errors, errors
                print(f"{label} {width}x{height}: tie receipt, alternate scoring, duplicate traces, "
                      "invalid header recovery, PN repair, six-lap recalculation and CSV download passed")
                page.close()
            browser.close()
    finally:
        server.shutdown()
        thread.join()
        server.server_close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    run(parser.parse_args().output)
