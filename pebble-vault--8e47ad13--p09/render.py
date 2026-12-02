"""Optional release rendering and interactive acceptance with local Chromium."""
import argparse
from pathlib import Path
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread
from shutil import which
from playwright.sync_api import sync_playwright
from vault import ROOT, LEVELS, Board

p = argparse.ArgumentParser()
p.add_argument('--out', type=Path, default=ROOT)
args = p.parse_args()
out = args.out.resolve()
(out/'evidence').mkdir(parents=True, exist_ok=True)
server = ThreadingHTTPServer(('127.0.0.1', 0), partial(SimpleHTTPRequestHandler, directory=ROOT))
Thread(target=server.serve_forever, daemon=True).start()
with sync_playwright() as api:
    with api.chromium.launch(executable_path=which('chromium'),args=['--no-sandbox']) as browser:
        page=browser.new_page(viewport={'width':1100,'height':810}, locale='zh-CN')
        failures=[]
        page.on('pageerror', lambda e: failures.append(str(e)))
        page.goto(f'http://127.0.0.1:{server.server_port}/index.html')
        page.evaluate('document.fonts.ready')
        for n, level in LEVELS.items():
            page.locator('[data-tab="'+n+'"]').click()
            sheet=page.locator('#room-'+n)
            def node(name):
                return sheet.locator('.node[data-name="'+name+'"]')
            node(level['goal']).click()
            assert '先在' in sheet.locator('.message').inner_text()
            sheet.locator('.coach').click()
            assert '下一手' in sheet.locator('.message').inner_text()
            node('A').click()
            node('A').click()
            sheet.locator('.coach').click()
            assert '最快还需' in sheet.locator('.message').inner_text()
            for _ in range(2):
                sheet.locator('.undo').click()
            moves=Board(level,level['cap']).solve()
            for i, move in enumerate(moves,1):
                node(move[1]).click()
                assert sheet.locator('.count').inner_text() == f'{i} 手'
                if i==3 and n=='03':
                    page.screenshot(path=out/'evidence/desktop.png')
            assert sheet.locator('.win').is_visible()
            page.reload()
            assert sheet.locator('.win').is_visible()
            sheet.locator('.undo').click()
            assert not sheet.locator('.win').is_visible()
            node(level['goal']).focus()
            page.keyboard.press('Enter')
            assert sheet.locator('.win').is_visible()
            print(n, len(moves), 'win / reload / undo / keyboard')
        page.set_viewport_size({'width':390,'height':844})
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        page.screenshot(path=out/'evidence/mobile.png')
        sheet.locator('.undo').click()
        sheet.locator('.coach').click()
        assert '放上 H' in sheet.locator('.message').inner_text()
        assert '最快还需 1 手' in sheet.locator('.message').inner_text()
        node(level['goal']).focus()
        page.keyboard.press('Enter')
        page.emulate_media(media='print')
        page.pdf(path=out/'campaign.pdf',print_background=True,prefer_css_page_size=True)
        assert not failures, failures
