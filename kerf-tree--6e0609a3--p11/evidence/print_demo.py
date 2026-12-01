"""Optional delivery check. Core CLI uses only the Python standard library."""
import argparse
from pathlib import Path
from shutil import which
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
cli = argparse.ArgumentParser(description="Print an offline Kerf Tree HTML work order to PDF.")
cli.add_argument("html", type=Path, nargs="?", default=root/"demo/cabinet.html")
cli.add_argument("-o", type=Path)
args = cli.parse_args()
output = args.o or args.html.with_suffix(".pdf")
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=which("chromium"), args=["--no-sandbox"])
    page = browser.new_page()
    page.route("**/*", lambda route: route.abort())
    page.set_content(args.html.read_text(encoding="utf-8"))
    page.emulate_media(media="print")
    print("sheets", page.locator("section").count(), "diagrams", page.locator("svg").count(),
          "tables", page.locator("table").count())
    page.pdf(path=str(output), prefer_css_page_size=True, print_background=True)
    browser.close()
