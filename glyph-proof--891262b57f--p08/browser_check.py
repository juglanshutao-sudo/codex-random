"""Exercise the exported static report using installed Chromium and Playwright."""
import argparse
import json
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from functools import partial
from threading import Thread
from pathlib import Path
from playwright.sync_api import sync_playwright


def check(report,out):
    out.mkdir(parents=True,exist_ok=True)
    handler=partial(SimpleHTTPRequestHandler,directory=str(report.parent.resolve()))
    with ThreadingHTTPServer(('127.0.0.1',0),handler) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever,daemon=True).start()
        import shutil
        browser=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
        evidence=[]
        for label,width,height in [('desktop',1200,820),('narrow',375,780)]:
            page=browser.new_page(viewport={'width':width,'height':height},device_scale_factor=1)
            page.goto(f'http://127.0.0.1:{server.server_port}/{report.name}')
            page.evaluate('document.fonts.ready')
            assert page.locator('article:visible').count()==5
            page.get_by_role('button',name='仅看差异').focus()
            page.keyboard.press('Enter')
            assert page.locator('article:visible').count()==1
            page.locator('summary').first.focus()
            page.keyboard.press('Enter')
            assert page.get_by_text('[0, 2)',exact=True).is_visible()
            assert page.evaluate('document.documentElement.scrollWidth<=window.innerWidth')
            page.screenshot(path=str(out/(label+'.png')))
            page.get_by_role('button',name='全部样文').click()
            assert page.locator('article:visible').count()==5
            evidence.append(dict(view=label,width=width,height=height,filter_counts=[5,1,5],
                                 keyboard_disclosure=True,horizontal_overflow=False))
            page.close()
        browser.close()
        server.shutdown()
        return evidence


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('report',type=Path)
    ap.add_argument('output',type=Path)
    args=ap.parse_args()
    print(json.dumps(check(args.report,args.output),indent=2))
