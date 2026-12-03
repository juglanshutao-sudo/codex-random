"""Replay an authored-by-reviewer counterfactual with keyboard and touch and compare its outcome with live play."""
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from functools import partial
from pathlib import Path
import threading,sys
from playwright.sync_api import sync_playwright

art=Path(__file__).parent
root=Path(sys.argv[1])
class Silent(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
with ThreadingHTTPServer(('127.0.0.1',0),partial(Silent,directory=root)) as server:
    threading.Thread(target=server.serve_forever,daemon=True).start()
    with sync_playwright() as d:
        b=d.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
        for phone in (False,True):
            mode='touch' if phone else 'keyboard'
            page=b.new_page(viewport={'width':390 if phone else 1280,'height':844 if phone else 900},is_mobile=phone,has_touch=phone)
            page.goto(f'http://127.0.0.1:{server.server_port}/')
            def action(sel):
                e=page.locator(sel)
                if phone:e.tap()
                else:
                    e.focus()
                    page.keyboard.press('Enter')
            def choice(sel,label):
                e=page.locator(sel)
                if phone:e.select_option(label=label)
                else:
                    e.focus()
                    page.keyboard.press('Home')
                    for _ in range(e.locator('option').all_text_contents().index(label)):page.keyboard.press('ArrowDown')
            def roster():
                return page.get_by_role('region',name='四球球位').aria_snapshot()
            def snap(steps,expect):
                ax=roster()
                assert all(t in ax for t in expect),ax
                print(mode,steps,ax)
            action('[data-i="1"]')
            snap('open',['蓝球 B5 主球','红球 C5 活球','黄球 H2 活球','黑球 I6 活球'])
            action('[data-ball="1"]')
            snap('contact',['蓝球 C5 主球','红球 C5 活球 · 待贴'])
            choice('#dest-blue','D5')
            choice('#dest-other','F5')
            action('#split')
            snap('split',['蓝球 D5 主球','红球 F5 死球'])
            action('#gate')
            snap('gate',['蓝球 E5 主球','红球 F5 活球 · 可碰'])
            action('#study')
            journal=page.evaluate('localStorage.getItem("pioneer-lawn.v1")')
            assert '实战 · 红球 F5' in page.locator('#study-actual').inner_text()
            choice('#study-other','B5')
            ax=page.locator('#study-dialog').aria_snapshot()
            print(mode,'study',ax)
            assert '试算 · 红球 B5' in ax and '过门后断连' in ax and '3 步' in ax
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
            page.screenshot(path=art/f'final-{mode}-own-study.png')
            page.keyboard.press('Escape')
            assert page.evaluate('localStorage.getItem("pioneer-lawn.v1")')==journal
            action('#undo'); action('#undo')
            choice('#dest-blue','D5');choice('#dest-other','B5')
            action('#split');action('#gate')
            assert '本回合断连' in page.locator('#controls').inner_text()
            snap('tested trial as real shot',['蓝球 E5 主球','红球 B5 活球','黄球 H2 活球','黑球 I6 活球'])
            print(mode,'confirmed loss',page.locator('#note').inner_text())
            page.close()
        b.close()
    server.shutdown()
