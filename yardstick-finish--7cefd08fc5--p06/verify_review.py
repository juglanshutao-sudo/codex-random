"""Reproduce V1 review findings, or verify repaired behaviour in the current browser."""
import argparse
import json
import shutil
import tempfile
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
from yardstick import Handler

SHEETS = {
    "starts": "group,start\nA,2026-02-01T10:00:00Z\n",
    "entries": "sail,boat,group,pn\n001,Alpha,A,1000\n002,Bravo,A,1000\n",
    "finishes": "sail,finish,laps,status\n001,2026-02-01T10:30:00Z,3,FIN\n"
                "002,2026-02-01T10:20:00Z,2,FIN\n001,2026-02-01T10:10:00Z,1,FIN\n"
}


def edit(page, data):
    page.locator("#open-inputs").click()
    for key, value in data.items():
        page.locator("#" + key).fill(value)
    page.get_by_role("button", name="Apply sheets").click()
    expect(page.locator("#editor")).not_to_be_visible()


def run(baseline):
    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        with sync_playwright() as pw, tempfile.TemporaryDirectory() as tmp:
            browser = pw.chromium.launch(executable_path=shutil.which("chromium"), args=["--no-sandbox"])
            p = browser.new_page()
            p.goto(f"http://127.0.0.1:{server.server_port}")
            expect(p.locator("#summary")).to_contain_text("4 scored")
            edit(p, SHEETS)
            p.locator("#order").select_option("line")
            boats = p.locator(".boat-link").all_text_contents()
            print("line view with reversed observations:", boats)
            assert boats[0].startswith("Bravo" if baseline else "Alpha")
            p.get_by_role("button", name="Alpha").click()
            expect(p.locator("#receipt")).to_contain_text("Record 1")
            expect(p.locator("#receipt")).to_contain_text("Record 3")
            if baseline:
                assert p.get_by_role("button", name="Save race copy").count() == 0
                p.reload()
                expect(p.locator("#summary")).to_contain_text("4 scored")
                print("V1 refresh: example fleet restored; no race-copy save/open")
            else:
                lines = SHEETS["finishes"].splitlines()
                edit(p, {"finishes": "\n".join([lines[0], *reversed(lines[1:])]) + "\n"})
                assert p.locator(".boat-link").first.text_content().startswith("Alpha")
                clean = "\n".join(lines[:3]) + "\n"
                edit(p, {"finishes": clean})
                p.locator("#precision").select_option("0.01")
                expect(p.locator("#rows")).to_contain_text("1800.00")
                with p.expect_download() as download:
                    p.get_by_role("button", name="Save race copy").click()
                dest = Path(tmp) / "review.race.json"
                download.value.save_as(dest)
                saved = json.loads(dest.read_text())
                assert saved["sheets"] == {**SHEETS, "finishes": clean}
                p.reload()
                expect(p.locator("#summary")).to_contain_text("4 scored")
                p.get_by_label("Open race copy").set_input_files(dest)
                expect(p.locator("#summary")).to_contain_text("2 scored")
                expect(p.locator("#precision")).to_have_value("0.01")
                assert p.locator("#rows td:first-child").all_text_contents() == ["=1", "=1"]
                expect(p.locator("#rows")).to_contain_text("1800.00")
                print("permuted source: Alpha still first; reopened edited sheets and policy: two =1 at 1800.00 s")
            browser.close()
        server.shutdown()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--baseline", action="store_true", help="only for the original V1 implementation")
    run(parser.parse_args().baseline)
