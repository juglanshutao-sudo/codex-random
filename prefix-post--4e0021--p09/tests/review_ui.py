"""Regression probes for the four findings in the two V1 review reports."""
import argparse
import json
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright, expect

parser = argparse.ArgumentParser()
parser.add_argument('--baseline', action='store_true')
args = parser.parse_args()
root = Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args): pass
server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(root)))
Thread(target=server.serve_forever, daemon=True).start()
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
    for width, height in [(1280,900), (390,844), (320,568)]:
        ctx = browser.new_context(viewport={'width':width,'height':height},has_touch=width<500)
        page = ctx.new_page()
        page.goto(f'http://127.0.0.1:{server.server_port}/index.html')
        page.locator('#guide').focus()
        page.keyboard.press('Tab')
        first = page.evaluate("document.activeElement.dataset.order ? 'order' : document.activeElement.dataset.route ? 'route' : '?' ")
        if not args.baseline:
            panels=[]
            for _ in range(20):
                panel = page.evaluate("document.activeElement.closest('.orders, .map')?.className || ''")
                if not panel: break
                panels.append(panel.split()[0]);page.keyboard.press('Tab')
            runs=[v for i,v in enumerate(panels) if i==0 or panels[i-1]!=v]
            assert runs==(['orders','map'] if width<741 else ['map','orders'])
        page.locator('[data-order="2"]').click()
        node = page.locator('[data-route="0"]'); node.scroll_into_view_if_needed()
        hit = node.evaluate('g=>{let r=g.getBoundingClientRect();return g.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2))}')
        if hit:
            if width<500: node.tap()
            else: node.click()
            expect(page.locator('#announcement')).to_contain_text('cannot carry')
        page.locator('#new').click();page.locator('#seed').fill('W'*64);page.locator('#begin').click()
        doc = page.evaluate('document.documentElement.scrollWidth')
        seed_ok = 'W'*64 in page.locator('#archiveStatus').inner_text()
        # Import the penultimate shift. Verify the board on the final actionable human shift,
        # at closure, and after undoing that last decision.
        record={'format':'prefix-post','version':1,'seed':'LATE','legs':[[{'mode':'pass'}]*8]}
        page.locator('#import').set_input_files({'name':'late.json','mimeType':'application/json','buffer':json.dumps(record).encode()})
        expect(page.locator('#announcement')).to_contain_text('Edition opened')
        status=page.locator('#orderCount').inner_text()
        deadlines=[text.splitlines()[-1] for text in page.locator('.order').all_inner_texts()]
        deadline=deadlines[0]
        page.locator('#pass').click();expect(page.locator('#ending')).to_be_visible();page.locator('#undo').click()
        assert page.locator('#orderCount').inner_text()==status
        assert [text.splitlines()[-1] for text in page.locator('.order').all_inner_texts()]==deadlines
        print(width,'firstTab', first,'centerHit',hit,'seedWidth',doc,'status',status,'deadline',deadline,flush=True)
        if not args.baseline:
            assert first==('order' if width<741 else 'route') and hit and doc==width and seed_ok
            assert 'shift 9/10' in status.lower() and all('Last chance' in d for d in deadlines)
        ctx.close()
    browser.close()
server.shutdown()
