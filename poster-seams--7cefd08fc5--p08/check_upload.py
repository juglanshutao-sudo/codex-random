"""Observe the empty-file workflow and extract paper instructions from the actual PDF."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys

import fitz
from playwright.sync_api import sync_playwright


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--project", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--baseline", action="store_true", help="expect the historical V1 failure")
    args = parser.parse_args()
    app = subprocess.Popen([sys.executable, "-u", str(args.project/"studio.py"), "--port", "0"],
                           stdout=subprocess.PIPE, text=True, stderr=subprocess.DEVNULL)
    try:
        url = app.stdout.readline().strip().split()[-1]
        with sync_playwright() as runtime:
            browser = runtime.chromium.launch(executable_path=shutil.which("chromium"),args=["--no-sandbox"])
            page = browser.new_page()
            page.goto(url)
            page.locator('a[download="tiles.pdf"]').wait_for()
            print("No file selected:", page.locator("#message").inner_text())
            page.locator("#file").set_input_files({"name":"empty.png","mimeType":"image/png","buffer":b""})
            page.locator("#compose").click()
            page.wait_for_function("!document.getElementById('compose').disabled")
            count=page.locator("a[download]").count()
            print("Selected empty file:", page.locator("#message").inner_text(), "| download links:", count)
            assert bool(count) == args.baseline
            if not args.baseline:
                assert "empty" in page.locator("#message").inner_text().lower()
                response=page.request.post(url+"/compose", data={"image":"","settings":{}})
                assert response.status==400 and "empty" in response.text().lower()
            page.locator("#file").set_input_files(args.project/"examples/wave-field.png")
            page.locator("summary").click()
            page.locator("#paper").select_option("Letter")
            page.locator("#orientation").select_option("landscape")
            page.locator("#compose").click()
            page.locator('a[download="tiles.pdf"]').wait_for()
            print("Recovery with valid source:",page.locator("#message").inner_text())
            with page.expect_download() as result:
                page.locator('a[download="assembly.pdf"]').click()
            with fitz.open(result.value.path()) as document:
                text=document[0].get_text()
            print("Assembly paper line:", next((i for i in text.splitlines() if "Tile stock" in i), "absent"))
            paper_line="Tile stock: Letter | 279.4 x 215.9 mm | landscape"
            assert (paper_line in text) != args.baseline
            browser.close()
    finally:
        app.terminate()
        app.wait()


if __name__=="__main__":
    main()
