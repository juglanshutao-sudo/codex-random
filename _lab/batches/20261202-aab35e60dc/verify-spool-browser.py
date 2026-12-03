"""Operate the tape library through its browser controls and check the exported replay."""
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from playwright.sync_api import sync_playwright, expect

def main():
    output = Path("evidence/screens")
    output.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ["CHROME_BIN"], args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1365, "height": 900})
        errors = []
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        page.goto("http://127.0.0.1:8116/")
        page.locator("#scene").select_option("hold")
        expect(page.locator("#clock")).to_have_text("t=0")
        page.screenshot(path=output / "desktop.png")
        page.get_by_role("button", name="FIFO 至首逾期").click()
        expect(page.locator("#clock")).not_to_have_text("t=0")
        for cmd in ("points", "rewind 14 fifo", "wait", "finish fifo", "compare"):
            page.locator("#cmd").fill(cmd)
            page.locator("#cmd").press("Enter")
            expect(page.locator("#message")).to_have_text("> " + cmd)
        expect(page.locator("#result")).to_contain_text("J5")
        page.screenshot(path=output / "comparison.png")
        page.locator("summary").click()
        with page.expect_download() as download:
            page.locator("#save").click()
        with TemporaryDirectory() as tmp:
            record = Path(tmp) / "shift.json"
            download.value.save_as(record)
            assert json.loads(record.read_text())["version"] == 1
            page.locator("#source").set_input_files(str(record))
            expect(page.locator("#message")).to_contain_text("shift.json")
        page.set_viewport_size({"width":390,"height":844})
        page.locator("#scene").select_option("hold")
        page.evaluate("window.scrollTo(0,0)")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.screenshot(path=output / "mobile.png")
        assert not errors, errors
        print("Passed case selection, scheduling, rollback, comparison, downloaded replay, reopen and mobile layout.")
        browser.close()

if __name__ == "__main__":
    main()
