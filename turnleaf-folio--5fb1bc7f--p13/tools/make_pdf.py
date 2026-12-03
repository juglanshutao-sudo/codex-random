"""Print the static exports produced by tools/build.cjs without loading external assets."""
import argparse
import json
import shutil
from pathlib import Path
import fitz
from playwright.sync_api import sync_playwright
parser=argparse.ArgumentParser()
parser.add_argument("directory",nargs="?",type=Path,default=Path(__file__).resolve().parents[1]/"exports",help="directory containing recipe.json, print.html and readings.html")
parser.add_argument("--chromium",default=shutil.which("chromium"),help="Chromium executable")
args=parser.parse_args()
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=args.chromium,args=["--no-sandbox","--disable-dev-shm-usage"])
    page=browser.new_page()
    for source,name,count in [("print","duplex",2),("readings","readings",len(json.loads((args.directory/"recipe.json").read_text())["states"]))]:
        page.set_content((args.directory/(source+".html")).read_text())
        page.evaluate("document.fonts.ready")
        data=page.pdf(prefer_css_page_size=True,print_background=True,display_header_footer=False)
        with fitz.open(stream=data,filetype="pdf") as doc:
            if len(doc)!=count:raise RuntimeError(f"{name}: expected {count} pages, got {len(doc)}")
        target=args.directory/(name+".pdf")
        target.write_bytes(data)
        print(f"{target}  {count} pages")
    browser.close()
