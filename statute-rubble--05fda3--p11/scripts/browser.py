"""Capture real offline interactions with desktop Chromium and touch emulation."""
from pathlib import Path
import json
import os
from threading import Thread
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from functools import partial
from playwright.sync_api import sync_playwright
base=Path(__file__).resolve().parents[1]
out=base/'docs/evidence'/os.environ.get('EVIDENCE_STAGE','v3')
out.mkdir(exist_ok=True)
solutions=json.loads((base/'examples/certificates.json').read_text())
class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args): pass

server=ThreadingHTTPServer(('127.0.0.1',0),partial(QuietHandler,directory=str(base)))
Thread(target=server.serve_forever,daemon=True).start()
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    print('chromium',browser.version)
    for width,height in [(1280,900),(390,844)]:
        mobile=width<600
        page=browser.new_page(viewport={'width':width,'height':height},has_touch=mobile, is_mobile=mobile)
        errors=[];page.on('pageerror',lambda e: errors.append(str(e)))
        page.goto(f'http://127.0.0.1:{server.server_port}/');page.locator('.cell').first.wait_for()
        page.evaluate('document.fonts.ready')
        print('viewport',width,height,'actual',page.evaluate('[innerWidth,innerHeight,document.documentElement.scrollWidth]'))
        assert page.evaluate('document.documentElement.scrollWidth===innerWidth')
        def click(locator):
            (locator.tap if mobile else locator.click)()
        def btn(id):return page.locator('#'+id)
        def move(act):
            if act.startswith('S'):
                click(page.locator('.lawbtn').nth(int(act[1])))
                click(btn('stamp'))
            elif mobile:click(page.locator('[data-move="'+act+'"]'))
            else: page.keyboard.press({'U':'ArrowUp','D':'ArrowDown','L':'ArrowLeft','R':'ArrowRight'}[act])
        for i,item in enumerate(solutions):
            click(page.locator('#volumes button').nth(i))
            if i==0:
                assert '先按 ↑' in btn('actionPrompt').inner_text()
                assert page.locator('[data-move="U"]').evaluate('el=>el.getBoundingClientRect().bottom <= innerHeight')
                assert '护碑' in page.locator('.symbol.protect').inner_text()
                click(btn('trySeal'));assert btn('showAfter').is_disabled() and btn('judge').is_hidden()
                assert '护碑' in btn('trialWalls').inner_text()
                click(btn('closeTrial'))
                click(btn('stamp'));assert '护碑' in btn('status').inner_text()
                assert btn('count').inner_text()=='00'
                move('U');click(btn('undo'));assert btn('count').inner_text()=='00'
                click(btn('help'));assert btn('manual').is_visible();click(btn('closeHelp'))
                move('U'); click(btn('reset'));assert btn('count').inner_text()=='00'
                page.evaluate('window.scrollTo(0,0)')
                page.screenshot(path=str(out/('B.png' if mobile else 'A.png')))
            if i==2:
                def live_snapshot():
                    return [btn(id).inner_text() for id in ('count','log','eyes','lawStatus','preview')]+[btn('board').get_attribute('aria-label'),page.locator('.lawbtn[aria-pressed=true]').inner_text()]
                before=live_snapshot()
                click(btn('solution'))
                for _ in range(4):click(btn('forward'))
                assert '山禁行' in page.locator('.lawbtn[aria-pressed=true]').inner_text()
                assert 'F3 · F4 · F5' in btn('preview').inner_text()
                assert '山门已开' in btn('lawStatus').inner_text()
                click(page.locator('.lawbtn').nth(1));click(btn('closeMovie'))
                assert before==live_snapshot()
                for action in 'UU':move(action)
                before=live_snapshot()
                click(btn('trySeal'));click(btn('judge'))
                assert '无解' in btn('verdict').inner_text() and '68' in btn('verdict').inner_text()
                assert 'B3' in btn('trialWalls').inner_text()
                click(btn('showNow'));assert btn('trialBoard').locator('.sealed').count()==0
                click(btn('showAfter'));assert btn('trialBoard').locator('.sealed').count()==3
                page.keyboard.press('ArrowDown');page.keyboard.press('x')
                click(btn('closeTrial'));assert before==live_snapshot()
                click(btn('reset'))
            for step,record in enumerate(item['trace'],1):
                move(record['action'])
                assert btn('count').inner_text()==str(step).zfill(2)
                if i==2 and step==3:
                    before=live_snapshot()
                    click(btn('trySeal'));click(btn('judge'))
                    assert '18 步' in btn('verdict').inner_text()
                    assert 'F3 新承墙' in btn('trialEyes').inner_text()
                    assert 'E1 山门' in btn('trialGate').inner_text()
                    for pos in ['F3','F4','F5']:assert pos in btn('trialWalls').inner_text()
                    page.screenshot(path=str(out/('F.png' if mobile else 'E.png')))
                    click(btn('showNow'));click(btn('showAfter'));click(btn('closeTrial'))
                    assert before==live_snapshot()
                if i==0 and step==5:
                    assert btn('stamp').is_hidden() and '前往出口' in btn('sealOutcome').inner_text()
                    assert len(page.locator('.bar.sealed').all())==3
                    assert 'B3 · C3 · D3' in btn('preview').inner_text()
                    click(btn('undo'));assert not page.locator('.bar.sealed').count()
                    move('S0')
                    page.evaluate('window.scrollTo(0,0)')
                    page.screenshot(path=str(out/('D.png' if mobile else 'C.png')))
            assert '出关' in btn('status').inner_text() or '三卷已结' in btn('status').inner_text()
            click(btn('replay'));click(btn('forward'));assert btn('count').inner_text()=='01'
            click(btn('back'));assert btn('count').inner_text()=='00'
            click(btn('closeMovie'));assert int(btn('count').inner_text())==item['steps']
            click(btn('solution'))
            for _ in range(item['steps']):click(btn('forward'))
            assert '已出关' in btn('movieText').inner_text()
            click(btn('closeMovie'))
            print('pass',width,i+1,item['steps'],'undo/replay/certificate')
            if i==2:print('trial UU S0 dead 68; URR S1 open E1, cover F3, remaining 18; live snapshot unchanged; replay step 4 selects S1; close restores S0')
        assert not errors,errors
        page.close()
    browser.close()
