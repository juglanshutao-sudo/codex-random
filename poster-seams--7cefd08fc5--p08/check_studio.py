"""Capture the real local workflow with Chromium. Writes to the specified folder."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys
import fitz
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parent

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("out",type=Path)
    ap.add_argument("--chromium",default=shutil.which("chromium"))
    args=ap.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    app=subprocess.Popen([sys.executable,"-u",str(ROOT/"studio.py"),"--port","0"],
                         stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True)
    try:
        url=app.stdout.readline().strip().split()[-1]
        with sync_playwright() as player:
            browser=player.chromium.launch(executable_path=args.chromium,args=["--no-sandbox"])
            for name,size in [("desktop",(1280,840)),("narrow",(390,844))]:
                page=browser.new_page(viewport={"width":size[0],"height":size[1]},reduced_motion="reduce")
                page.goto(url)
                page.wait_for_selector('a[download="tiles.pdf"]')
                page.locator("#file").set_input_files(ROOT/"examples/wave-field.png")
                page.locator("#width").fill("465")
                page.locator("#width").press("Enter")
                page.wait_for_function("document.querySelector('#message').textContent.includes('465.0 ×')")
                tile=page.get_by_role("button",name="Select R2C2")
                tile.focus()
                tile.press("Enter")
                assert page.locator("#result").text_content().startswith("R2C2")
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                with page.expect_download() as job:
                    page.get_by_text("Print tiles ↓").click()
                with fitz.open(job.value.path()) as pdf:
                    assert len(pdf)==4
                    before=pdf[3].get_pixmap().samples
                with page.expect_download() as reprint:
                    page.get_by_role("button",name="Reprint R2C2").click()
                with fitz.open(reprint.value.path()) as pdf:
                    assert len(pdf)==1 and "R2C2" in pdf[0].get_text()
                    assert pdf[0].get_pixmap().samples==before
                page.locator("#reprintStatus").get_by_text("1 sheet at original scale",exact=False).wait_for()
                page.screenshot(path=str(args.out/f"{name}.png"),full_page=True)
                page.locator("summary").click()
                page.locator("#overlap").fill("900")
                page.locator("#compose").click()
                page.get_by_text("Need a 50 mm image window",exact=False).wait_for()
                assert page.locator('a[download="tiles.pdf"]').count()==0
                print(name,"upload, 465 mm, R2C2 keyboard selection, PDF 4 sheets, selected reprint 1/4 pixel identical, error recovery state, no horizontal overflow")
                page.close()
            browser.close()
    finally:
        app.terminate()
        app.wait()

if __name__=="__main__":
    main()
