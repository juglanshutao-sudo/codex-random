"""Check editable but unprintable drafts, printable graphemes and actual glyph ink."""
import argparse
import json
import shutil
import tempfile
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from threading import Thread
import runpy

import pymupdf
from playwright.sync_api import sync_playwright

REVIEWS=Path(__file__).resolve().parent
read_print=runpy.run_path(str(REVIEWS/"p16-probe.py"))["read_print"]


def test(site):
    records=[]
    with tempfile.TemporaryDirectory() as tmp, ThreadingHTTPServer(("127.0.0.1",0),partial(SimpleHTTPRequestHandler,directory=str(site))) as httpd, sync_playwright() as p:
        Thread(target=httpd.serve_forever,daemon=True).start()
        browser=p.chromium.launch(executable_path=shutil.which("chromium"))
        page=browser.new_page(accept_downloads=True)
        page.goto(f"http://127.0.0.1:{httpd.server_port}/")
        field=page.locator("#verse0")
        for name,verse,printable in (("zero-width space","一\u200b二",False),
                   ("direction isolate","壹\u2067貳",False),("standalone VS","\ufe0f",False),
                   ("Braille blank","\u2800",False),("combining accent","e\u0301",True),
                   ("connected emoji","👩‍💻",True),("ideographic VS","一\ufe00",True)):
            field.fill(verse)
            assert page.locator("#print").is_enabled()==printable==page.locator("#svg").is_enabled()
            records.append([name,page.locator("#count0").inner_text(),printable])
        field.fill("一\u200b二")
        with page.expect_download() as event:
            page.locator("#save").click()
        draft=Path(tmp)/"draft.json"
        event.value.save_as(draft)
        assert json.loads(draft.read_text())["texts"][0]=="一\u200b二"
        field.fill("旧")
        page.locator("#file").set_input_files(draft)
        page.wait_for_function("document.querySelector('#verse0').value.includes('二')")
        assert field.input_value()=="一\u200b二" and page.locator("#print").is_disabled()
        pdf=Path(tmp)/"letter.pdf"
        page.pdf(path=pdf,prefer_css_page_size=True,print_background=True)
        with pymupdf.open(pdf) as doc:
            assert len(doc)==1 and "修正" in doc[0].get_text()
        field.fill("一花二")
        page.pdf(path=pdf,prefer_css_page_size=True,print_background=True)
        result=read_print(pdf,1)
        assert result["readings"][0]=="一花二" and all(v>0 for v in result["first_turn_dark_pixels"][:3])
        assert all(v==0 for v in result["first_turn_dark_pixels"][3:])
        browser.close()
        httpd.shutdown()
    return dict(boundaries=records, roundtrip_invalid_preserved=True,forced_invalid_print_pages=1,
                repaired_print=result)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--site",type=Path,default=REVIEWS.parent)
    args=parser.parse_args()
    print(json.dumps(test(args.site),ensure_ascii=False,indent=2))
