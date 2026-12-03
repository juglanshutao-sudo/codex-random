"""Exercise append, save, reopen, stale hold and withdrawal through the browser."""
import argparse
import json
import shutil
import tempfile
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
from yardstick import Handler, unpack_copy
from verify_review import edit


def record(page, pick, reason, screenshot=None):
    page.locator("#ruling-record").select_option(pick)
    page.locator("#ruling-officer").fill("Morgan Lee")
    page.locator("#ruling-reason").fill(reason)
    if screenshot:
        assert page.locator("#ruling").evaluate("d => d.scrollWidth <= d.clientWidth")
        page.screenshot(path=screenshot)
    page.get_by_role("button", name="Record ruling").click()
    expect(page.locator("#ruling")).not_to_be_visible()


def run(out):
    out.mkdir(parents=True, exist_ok=True)
    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        with sync_playwright() as pw, tempfile.TemporaryDirectory() as tmp:
            browser = pw.chromium.launch(executable_path=shutil.which("chromium"), args=["--no-sandbox"])
            for name, width, height in [("desktop", 1280, 1000), ("mobile", 390, 844)]:
                p = browser.new_page(viewport=dict(width=width, height=height), reduced_motion="reduce")
                errors = []
                p.on("pageerror", lambda exc: errors.append(str(exc)))
                p.goto(f"http://127.0.0.1:{server.server_port}")
                expect(p.locator("#summary")).to_contain_text("4 scored")
                p.locator("#order").select_option("held")
                p.get_by_role("button", name="East Wind").click()
                p.get_by_role("button", name="Resolve observations").click()
                record(p, "7", "Backup finish sheet confirms record 7; record 8 repeated the call.",
                       out / (name + "-decision.png"))
                expect(p.locator("#summary")).to_contain_text("5 scored")
                expect(p.locator("#policy-note")).to_contain_text("Common laps: 8")
                expect(p.locator("#boat")).to_have_text("East Wind")
                expect(p.locator("#receipt")).to_contain_text("Set aside")
                p.locator(".history-item summary").click()
                expect(p.locator(".history-item details p").last).to_contain_text("#8")
                if name == "desktop":
                    p.evaluate("window.scrollTo(0,0)")
                else:
                    p.locator("#audit").evaluate("a => a.scrollIntoView({block: 'start'})")
                p.screenshot(path=out / (name + "-audit.png"), full_page=name == "desktop")
                assert p.evaluate("document.documentElement.scrollWidth === innerWidth")
                with p.expect_download() as d:
                    p.get_by_role("button", name="Save race copy").click()
                saved = Path(tmp) / "ruled.json"
                d.value.save_as(saved)
                bundle = json.loads(saved.read_text())
                assert unpack_copy(bundle)["rows"][0]["corrected"] == "1885"
                p.reload()
                expect(p.locator("#summary")).to_contain_text("4 scored")
                p.get_by_label("Open race copy").set_input_files(saved)
                expect(p.locator("#summary")).to_contain_text("5 scored")
                bad = Path(tmp) / "bad.json"
                bad.write_text(json.dumps({**bundle, "rulings": [{**bundle["rulings"][0], "source_id": "0"*64}]}))
                p.get_by_label("Open race copy").set_input_files(bad)
                expect(p.locator("#alert")).to_contain_text("fingerprint mismatch")
                expect(p.locator("#summary")).to_contain_text("5 scored")
                edit(p, {"finishes": bundle["sheets"]["finishes"].replace("00:18:15", "00:18:14")})
                expect(p.locator("#summary")).to_contain_text("4 scored")
                p.get_by_role("button", name="East Wind").click()
                expect(p.locator("#receipt")).to_contain_text("stale ruling")
                p.get_by_role("button", name="Review ruling").click()
                record(p, "8", "Revised time verified by the recorder.")
                expect(p.locator("#receipt")).to_contain_text("1908 s")
                p.get_by_role("button", name="Review ruling").click()
                record(p, "withdraw", "Committee requested a fresh review.")
                expect(p.locator("#receipt")).to_contain_text("Ruling history · withdrawn")
                expect(p.locator("#summary")).to_contain_text("4 scored")
                assert p.locator(".history-item").count() == 3 and not errors
                print(f"{name} {width}x{height}: unresolved → record 7 (1885s / common 8) → saved and reopened"
                      " → tampered copy rejected → stale hold → record 8 (1908s) → withdrawn; 3 events retained")
                p.close()
            browser.close()
        server.shutdown()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    run(parser.parse_args().output)
