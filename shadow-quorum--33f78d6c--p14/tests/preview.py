"""Capture the F4 counterexample against any supplied source directory."""
import argparse
import functools
import json
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright

def snapshot(page):
    return {
        "score": [int(page.locator(i).inner_text()) for i in ("#red-score", "#blue-score")],
        "regionCount": page.locator(".zone").count(),
        "regionLedger": page.locator("#zones").inner_text(),
        "ownership": page.locator(".cell").evaluate_all("(items) => items.map(x => x.dataset.owner).join('')"),
        "cellVotes": page.locator('.cell[aria-label*="空格"]').evaluate_all("(items) => items.map(x => x.getAttribute('aria-label'))"),
        "e1": page.locator('[data-cell="4"]').get_attribute("data-owner"),
        "beams": page.locator("#beams").evaluate("el => [...el.querySelectorAll('line')].map(l => [l.x1.baseVal.value,l.y1.baseVal.value,l.x2.baseVal.value,l.y2.baseVal.value,l.classList.contains('beam-1')?1:2])"),
    }

if __name__ == "__main__":
    opts=argparse.ArgumentParser()
    opts.add_argument("--root",type=Path,default=Path.cwd())
    opts.add_argument("--browser",default="/usr/bin/chromium")
    args=opts.parse_args()
    class Quiet(SimpleHTTPRequestHandler):
        def log_message(self,*args): pass
    server=ThreadingHTTPServer(("127.0.0.1",0),functools.partial(Quiet,directory=args.root))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=args.browser,args=["--no-sandbox","--disable-dev-shm-usage"])
        page=b.new_page()
        page.goto("http://127.0.0.1:"+str(server.server_port))
        page.locator("#new").click()
        page.locator('input[value="local"]').check()
        page.locator("#start").click()
        page.locator("#audit summary").click()
        before=snapshot(page)
        page.locator('[data-cell="26"]').click()
        trial=snapshot(page)
        page.locator("#place").click()
        after=snapshot(page)
        print(json.dumps({"opening":before,"F4Preview":trial,"F4Committed":after,
                          "previewMatchesCommit":trial==after},indent=2,ensure_ascii=False))
        b.close()
