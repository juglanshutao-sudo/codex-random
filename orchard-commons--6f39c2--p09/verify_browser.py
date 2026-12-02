"""Exercise the published HTTP entry point; optionally regenerate PNG evidence."""
import argparse
import json
import functools
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import shutil
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
args = argparse.ArgumentParser(description=__doc__)
args.add_argument('--screens', action='store_true')
args = args.parse_args()
cases = json.loads((ROOT / 'evidence/core-probe.json').read_text())
class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


handler = functools.partial(QuietHandler, directory=str(ROOT))
with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server, sync_playwright() as pw:
    threading.Thread(target=server.serve_forever, daemon=True).start()
    browser = pw.chromium.launch(executable_path=shutil.which('chromium'), args=['--no-sandbox'])
    for width,height,tag in [(1200,850,'desktop'),(390,844,'mobile'),(320,690,'compact')]:
        ctx=browser.new_context(viewport=dict(width=width,height=height), is_mobile=width<700, has_touch=width<700, reduced_motion='reduce')
        page=ctx.new_page()
        errors=[]
        page.on('pageerror',lambda exc:errors.append(str(exc)))
        page.goto(f'http://127.0.0.1:{server.server_port}/index.html')
        if tag == 'desktop':
            other=ctx.new_page()
            other.goto(page.url)
            page.locator('[data-region="2"]').click()
            page.locator('[data-cell="1"]').click()
            assert '断开' not in page.locator('#status').inner_text()
            page.locator('#check').click()
            assert '第 2 格' in page.locator('#status').inner_text()
            other.locator('[data-level="1"]').click()
            page.reload()
            assert '已划 4 / 12' in page.locator('#progress').inner_text()
            page.locator('#clear').click()
            page.locator('#check').click()
            assert '可以完成' in page.locator('#status').inner_text()
            other.close()
            print('locally legal dead end, exact cover and navigation in stale tab passed')

        def cell(i): return page.locator(f'[data-cell="{i}"]')
        def press_cell(i):
            (cell(i).tap if width < 700 else cell(i).click)()
        if tag=='desktop' and args.screens:
            page.screenshot(path=str(ROOT/'evidence/desktop.png'), full_page=True)
        # Switch territory, remove its only non-well cell, restore by undo.
        press_cell(3)
        assert '断开' in page.locator('#status').inner_text()
        if tag=='desktop':
            cell(3).press('ArrowLeft')
            assert page.evaluate('document.activeElement.dataset.cell')=='2'
            page.keyboard.press('2')
            assert page.locator('[data-region="1"]').get_attribute('aria-pressed')=='true'
            page.keyboard.press('Control+z')
        else:
            page.locator('#undo').tap()
        assert '已划 3 / 12' in page.locator('#progress').inner_text()
        if tag == 'compact':
            page.locator('[data-level="3"]').tap()
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
            assert cell(1).bounding_box()['width'] >= 42
            print(tag, 'six-column cell width',cell(1).bounding_box()['width'])
            ctx.close()
            continue
        for number,case in enumerate(cases):
            level=case['puzzle']
            for zone,cells in case['solution'].items():
                well=level['wells'][int(zone)]
                press_cell(well)
                for c in cells:
                    if c!=well: press_cell(c)
                if number==0 and zone=='1' and tag=='mobile' and args.screens:
                    page.screenshot(path=str(ROOT/'evidence/mobile.png'),full_page=True)
                if number==0 and zone=='0':
                    before=page.locator('#progress').inner_text()
                    page.reload()
                    assert page.locator('#progress').inner_text()==before
            assert '分畦完成' in page.locator('#status').inner_text() or '全部完成' in page.locator('#status').inner_text()
            if number==3 and args.screens and tag=='desktop':
                page.screenshot(path=str(ROOT/'evidence/completed.png'),full_page=True)
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
            if number<3: page.locator('#next').click()
        page.locator('#clear').click()
        assert '全部完成' not in page.locator('#status').inner_text()
        page.locator('#undo').click()
        assert '全部完成' in page.locator('#status').inner_text()
        page.reload()
        assert '全部完成' in page.locator('#status').inner_text()
        page.evaluate("localStorage.clear(); sessionStorage.clear(); localStorage.setItem('orchard-commons.v1','{')")
        page.reload()
        assert '已划 3 / 12' in page.locator('#progress').inner_text()
        assert not errors, errors
        print(tag,'all 4 solved, reload, undo, reset, progress, storage recovery, viewport passed')
        ctx.close()
    browser.close()
