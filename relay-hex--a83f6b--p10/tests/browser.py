"""Real Chromium playthroughs. Set CHROMIUM if the binary has a custom path."""
import json
import os
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = [24, 'swap', 8, 17, 15, 10, 22, 3, 29, 30, 36, 37, 0, 44]
def run():
    directory = partial(SimpleHTTPRequestHandler, directory=ROOT)
    with ThreadingHTTPServer(('127.0.0.1', 39110), directory) as server, sync_playwright() as pw:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        url = 'http://127.0.0.1:39110/index.html'
        browser = pw.chromium.launch(executable_path=os.getenv('CHROMIUM','/usr/bin/chromium'),
                                     args=['--no-sandbox'])
        context = browser.new_context(viewport={'width':1280,'height':850}, accept_downloads=True)
        p = context.new_page()
        errors = []
        p.on('pageerror', lambda err: errors.append(str(err)))
        p.goto(url)
        def cell(i):
            return p.locator(f'.cell[data-i="{i}"]')
        def new(mode):
            p.locator('#new').click()
            p.locator(f'input[value="{mode}"]').check()
            p.get_by_role('button', name='Start match').click()
            p.wait_for_function("arg=>JSON.parse(localStorage.getItem('relay-hex.match.v1'))?.mode===arg", arg=mode)
        def turns():
            return p.locator('#moves li').count()
        new('local')
        for k,action in enumerate(SAMPLE):
            if action == 'swap':
                p.locator('#swap').click()
                expect(p.locator('#seat1')).to_have_text('Player 2')
                expect(p.locator('#seat2')).to_have_text('Player 1')
            elif k == 0:
                cell(23).focus()
                p.keyboard.press('ArrowRight')
                expect(cell(24)).to_be_focused()
                assert cell(24).locator('.tile').evaluate('e=>getComputedStyle(e).strokeWidth')=='3.4px'
                p.keyboard.press('Enter')
                expect(cell(24)).to_have_attribute('aria-label','D4, Copper')
            else:
                cell(action).click()
            if k==0:
                cell(24).click(force=True)
                assert turns()==1
        expect(p.locator('#status')).to_have_text('Copper wins.')
        assert p.locator('.win-trace').count()==1 and turns()==len(SAMPLE)
        p.screenshot(path=ROOT/'evidence/desktop.png',full_page=True)
        cell(48).click(force=True)
        assert turns()==len(SAMPLE)
        assert not cell(48).evaluate('e => document.activeElement===e')
        exchange=p.get_by_role('button', name='Review turn 2, Exchange')
        exchange.focus()
        p.keyboard.press('Enter')
        expect(exchange).to_be_focused()
        p.keyboard.press('Tab')
        expect(p.get_by_role('button', name='Review turn 1, D4')).to_be_focused()
        expect(p.locator('#phase')).to_have_text('Replay')
        expect(p.locator('#seat1')).to_have_text('Player 2')
        p.locator('#prev').click()
        expect(p.locator('#seat1')).to_have_text('Player 1')
        cell(20).click(force=True)
        assert turns()==len(SAMPLE)
        p.locator('#live').click()
        with p.expect_download() as download: p.locator('#save').click()
        target=ROOT/'evidence/example-match.json'
        download.value.save_as(target)
        assert json.loads(target.read_text())['moves']==SAMPLE
        p.reload()
        expect(p.locator('#status')).to_have_text('Copper wins.')
        p.locator('#upload').set_input_files({'name':'bad.json','mimeType':'application/json',
            'buffer':b'{"version":1,"mode":"local","moves":[1,1]}'})
        expect(p.locator('#notice')).to_contain_text('already')
        assert turns()==len(SAMPLE)
        new('solo-second')
        expect(p.locator('#swap')).to_be_visible()
        p.locator('#swap').click()
        expect(p.locator('#seat1')).to_have_text('You')
        counts=[]
        for _ in range(50):
            p.wait_for_function("document.querySelector('.cell[data-active=true]') || document.querySelector('.win-trace')")
            if p.locator('.win-trace').count():break
            played=p.locator('.cell[data-active=true]').first
            counts.append(int(played.get_attribute('data-i')))
            played.click()
        expect(p.locator('#status')).to_contain_text('wins.')
        solo_finished=p.locator('#status').text_content()
        solo_record=json.loads(p.evaluate("localStorage.getItem('relay-hex.match.v1')"))
        new('solo-first');cell(24).click()
        expect(p.locator('#seat1')).to_have_text('Computer')
        expect(p.locator('#seat2')).to_have_text('You')
        new('local')
        for i in [42,0,43,1,28,2,29,3,35,4,36,5,21,6]:cell(i).click()
        expect(p.locator('#status')).to_have_text('Mint wins.')
        p.locator('#upload').set_input_files(target)
        expect(p.locator('#status')).to_have_text('Copper wins.')
        fork_branches=[]
        for defence,answer in [(15,30),(30,15)]:
            p.locator('#upload').set_input_files(ROOT/'evidence/fork-study.json')
            p.wait_for_function("JSON.parse(localStorage.getItem('relay-hex.match.v1')).moves.at(-1)===36")
            cell(defence).click()
            expect(p.locator('#status')).to_have_text('Copper wins.')
            moves=json.loads(p.evaluate("localStorage.getItem('relay-hex.match.v1')"))['moves']
            assert moves[-3:]==[36,defence,answer]
            fork_branches.append(moves[-3:])
        mobile=browser.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,device_scale_factor=1)
        m=mobile.new_page();m.goto(url)
        m.locator('.cell[data-i="24"]').tap()
        expect(m.locator('#seat1')).to_have_text('Computer')
        m.locator('#example').tap();m.get_by_role('button',name='Open example',exact=True).tap()
        expect(m.locator('#status')).to_have_text('Copper wins.')
        assert m.evaluate('document.documentElement.scrollWidth===innerWidth')
        m.screenshot(path=ROOT/'evidence/phone.png',full_page=True)
        assert not errors,errors
        print(json.dumps({'localCopper':SAMPLE,'localMint':'completed','soloResult':solo_finished,
                          'solo':solo_record,'humanForkDefences':fork_branches,'viewportDesktop':[1280,850],'viewportPhone':[390,844],
                          'recordFocusRetained':True,'pointerFocusOnDisabledCell':False,'hexKeyboardFocus':True,'replayAcrossSwap':True,'downloadImportRoundtrip':True,'invalidRejected':True,
                          'reloaded':True,'pageErrors':errors},indent=2))
        browser.close()
if __name__=='__main__':run()
