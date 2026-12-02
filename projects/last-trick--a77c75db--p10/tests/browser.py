"""Browser acceptance from the normal entry point; no game internals called."""
import functools
import http.server
import json
import os
from pathlib import Path
import threading
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'evidence'
class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args): pass

def run():
    handler = functools.partial(QuietHandler, directory=str(ROOT))
    with http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler) as server, sync_playwright() as pw:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        browser = pw.chromium.launch(executable_path=os.environ.get('CHROMIUM', '/usr/bin/chromium'),args=['--no-sandbox'])
        url = f'http://127.0.0.1:{server.server_port}/'
        errors = []
        print("Chromium", browser.version)
        def open_page(width,height):
            page = browser.new_page(viewport={'width':width,'height':height},device_scale_factor=1)
            page.on('pageerror',lambda exc:errors.append(str(exc)))
            page.goto(url)
            page.locator('button[data-card]').first.wait_for()
            page.evaluate('document.fonts.ready')
            return page
        def check_table(page):
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
            for card in page.locator('button[data-card]:enabled').all():
                box = card.bounding_box()
                assert box['width']>=44 and box['height']>=44
                assert card.evaluate('(e)=>{const r=e.getBoundingClientRect();return e.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2))}')
        def select(page,cards):
            for card in cards:
                page.locator(f'button[data-card="{card}"]').click()
        def save(page,name):
            with page.expect_download() as dl:
                page.locator('#export').click()
            path=OUT/(name+'.json')
            dl.value.save_as(path)
            rec=json.loads(path.read_text())
            assert len(rec['actions'])==12
            print(name,page.locator('#status').inner_text(), ' '.join('NESW'[a['seat']]+a['card'] for a in rec['actions']))
            return path
        desktop=open_page(1365,864)
        check_table(desktop)
        desktop.screenshot(path=OUT/'desktop.png',full_page=True)
        desktop.locator('#rules').click()
        assert desktop.locator('dialog').is_visible()
        desktop.keyboard.press('Escape')
        desktop.locator('#hint').click()
        assert '♥5 → 3' in desktop.locator('#hintbox').inner_text()
        desktop.locator('[data-card="H5"]').focus()
        desktop.keyboard.press('Enter')
        assert desktop.locator('[data-card="CQ"]').is_disabled()
        before=desktop.locator('#status').inner_text()
        desktop.reload()
        assert desktop.locator('#status').inner_text()==before
        select(desktop,['HK','CQ','CK','CA','S2'])
        assert desktop.locator('#status').inner_text()=='挑战成功 · 南北取得 3 墩'
        trump_win=save(desktop,'trump-win')
        desktop.locator('#review').click()
        desktop.locator('#next').click()
        assert desktop.locator('#branch').is_disabled()
        desktop.locator('#prev').click()
        desktop.locator('#branch').click()
        select(desktop,['CA','CQ','CK','S2','HK','H5'])
        assert desktop.locator('#status').inner_text()=='未达目标 · 南北取得 1 墩'
        save(desktop,'trump-loss')
        desktop.locator('#review').click()
        desktop.locator('#next').click()
        desktop.locator('#mistake').click()
        assert '少保 2 墩' in desktop.locator('#analysis').inner_text()
        desktop.screenshot(path=OUT/'review.png',full_page=True)
        desktop.reload()
        assert '少保 2 墩' in desktop.locator('#analysis').inner_text()
        desktop.locator('#file').set_input_files(trump_win)
        desktop.wait_for_function("document.querySelector('#status').textContent.includes('挑战成功')")
        desktop.locator('#file').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':b'{"format":"last-trick/1"}'})
        desktop.wait_for_function("document.querySelector('#notice').textContent.includes('导入失败')")
        assert '挑战成功' in desktop.locator('#status').inner_text()
        mobile=open_page(390,844)
        mobile.locator('#puzzles').select_option('02')
        check_table(mobile)
        mobile.screenshot(path=OUT/'mobile.png',full_page=True)
        select(mobile,['H6','H9','S4','C6','S8','C7'])
        assert '挑战成功' in mobile.locator('#status').inner_text()
        save(mobile,'nt-win')
        mobile.locator('#restart').click()
        select(mobile,['C6','S4','S8','C7','H9','H6'])
        assert '未达目标' in mobile.locator('#status').inner_text()
        save(mobile,'nt-loss')
        mobile.locator('#review').click()
        assert '少保 2 墩' in mobile.locator('#analysis').inner_text()
        mobile.locator('#branch').click()
        mobile.locator('[data-card="H6"]').click()
        mobile.reload()
        assert '南座出牌' in mobile.locator('#status').inner_text()
        assert not errors,errors
        print('PASS desktop and mobile. Four complete routes, keyboard, hint, forced follow, reload, review, fork, restart, export/import and bad import.')
        browser.close()
        server.shutdown()
if __name__=='__main__':
    run()
