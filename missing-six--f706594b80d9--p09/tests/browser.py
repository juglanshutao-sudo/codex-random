"""Real-browser walkthrough. Run from project root with Python Playwright and Chromium."""
import base64
import functools
import json
import os
from pathlib import Path
import threading
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
shots = root / 'evidence'
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

server = ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=str(root)))
threading.Thread(target=server.serve_forever, daemon=True).start()
url = f'http://127.0.0.1:{server.server_port}/'
sample = json.loads((root/'examples/match.json').read_text())
try:
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get('CHROMIUM', '/usr/bin/chromium'),
                                     args=['--no-sandbox'])
        page = browser.new_page(viewport={'width':1280,'height':900}, device_scale_factor=1,
                                reduced_motion='reduce',permissions=['clipboard-read','clipboard-write'])
        errors = []
        page.on('pageerror', lambda err:errors.append(str(err)))
        page.goto(url)
        page.locator('#roll').wait_for()
        page.screenshot(path=str(shots/'desktop.png'))
        page.click('#rules')
        assert page.locator('dialog').is_visible()
        page.keyboard.press('Escape')
        page.click('#setup')
        page.click('[data-s="0"][data-i="0"]')
        page.click('[data-s="0"][data-i="1"]')
        page.click('[data-s="0"][data-i="0"]')
        assert '3号' in page.locator('[data-s="0"][data-i="0"]').get_attribute('aria-label')
        page.click('[data-s="1"][data-i="0"]');page.click('[data-s="1"][data-i="1"]')
        assert '3号' in page.locator('[data-s="1"][data-i="0"]').get_attribute('aria-label')
        page.click('#begin')
        assert page.locator('[data-pos="24"] .token').inner_text()=='3'
        page.evaluate('localStorage.clear()');page.reload()
        page.click('#tab-learn')
        for i, (dest, wrong, answer) in enumerate([(7,0,1),(12,0,2),(5,1,0)]):
            if i==2:
                page.click('[data-pos="6"]')
                assert '免掷' in page.locator('.statusline').inner_text()
            page.click(f'[data-pos="{dest}"]')
            page.click(f'[data-answer="{wrong}"]')
            assert page.locator('.statusline').is_visible()
            page.click(f'[data-answer="{answer}"]')
            if i==1:
                page.screenshot(path=str(shots/'study.png'))
            page.locator('#nextLesson').wait_for(state='visible')
            page.click('#nextLesson')
        assert page.locator('#roll').is_visible()
        # Supply a repeatable physical-die sequence through the browser entropy interface.
        # All production clicks, board validation, copying and export remain enabled.
        rolls=[m[0]-1 for m in sample['moves'] if m[0]]
        page.evaluate('(a)=>{window.testDice=a; crypto.getRandomValues=(w)=>{w[0]=window.testDice.shift();return w;};}',rolls)
        for i, (roll,source,dest) in enumerate(sample['moves']):
            if roll:
                page.click('#roll')
                if i==0:
                    page.reload()
                    page.screenshot(path=str(shots/'move.png'))
                    assert page.locator('#roll').count()==0
                    assert page.locator('.cell.selected').get_attribute('data-pos')==str(source)
                    page.evaluate('(a)=>{window.testDice=a; crypto.getRandomValues=(w)=>{w[0]=window.testDice.shift();return w;};}',rolls[1:])
            # Pick by number even if the destination is another eligible friendly piece.
            stone=page.locator(f'[data-pos="{source}"] .token').inner_text()
            page.click(f'[data-piece="{stone}"]')
            if i==0:
                # A1 -> B2 by keyboard after choosing the piece.
                page.keyboard.press('ArrowRight');page.keyboard.press('ArrowDown')
                assert page.locator(':focus').get_attribute('data-pos')==str(dest)
                page.keyboard.press('Enter')
            else:
                page.click(f'[data-pos="{dest}"]')
                if page.locator('#take-piece').is_visible():page.click('#take-piece')
        assert '获胜' in page.locator('.turn-head h2').inner_text()
        actual=page.evaluate("JSON.parse(localStorage.getItem('missing-six.match.v1'))")
        assert actual==sample
        page.click('#view')
        page.screenshot(path=str(shots/'replay.png'))
        for _ in sample['moves']:page.click('#prev')
        assert '起始布阵' in page.locator('.turn-head').inner_text()
        for idx, (_,_,dest) in enumerate(sample['moves']):
            page.click('#next')
            assert page.locator('.cell.last').get_attribute('data-pos')==str(dest)
        page.click('#exchange')
        page.fill('#code','{"version":1,"layout":[],"moves":[],"pending":null}')
        page.click('#decode')
        assert '无法读取' in page.locator('#feedback').inner_text()
        page.click('#copy')
        share=page.evaluate('navigator.clipboard.readText()')
        assert json.loads(base64.b64decode(share.split('#r=')[1]))==sample
        with page.expect_download() as download:
            page.click('#download')
        assert json.loads(Path(download.value.path()).read_text())==sample
        page.click('#sample')
        assert '抵达对角' in page.locator('#action p').inner_text()
        small=browser.new_page(viewport={'width':375,'height':812},is_mobile=True,has_touch=True,device_scale_factor=1,reduced_motion='reduce')
        small.goto(share)
        assert '抵达对角' in small.locator('#action p').inner_text()
        small.click('#tab-play')
        assert small.locator('#roll').is_visible()
        small.screenshot(path=str(shots/'mobile.png'),full_page=True)
        assert small.evaluate('document.documentElement.scrollWidth===innerWidth')
        small.click('#roll')
        small.locator('.cell.target').first.tap()
        assert 'TURN 02'==small.locator('#counter').inner_text()
        small.set_viewport_size({'width':320,'height':650})
        assert small.evaluate('document.documentElement.scrollWidth===innerWidth')
        solo=json.loads((root/'examples/last-stone.json').read_text())
        second=browser.new_page()
        second.goto(url)
        second.evaluate('(a)=>{window.testDice=a; crypto.getRandomValues=(w)=>{w[0]=window.testDice.shift();return w;};}',[m[0]-1 for m in solo['moves'] if m[0]])
        for roll, source, dest in solo['moves']:
            if roll:
                second.click('#roll')
            else:
                assert second.locator('#roll').count()==0
                assert '只剩一枚棋' in second.locator('#action p').inner_text()
            n=second.locator(f'[data-pos="{source}"] .token').inner_text()
            second.click(f'[data-piece="{n}"]')
            second.click(f'[data-pos="{dest}"]')
            if second.locator('#take-piece').is_visible():second.click('#take-piece')
        assert '清空对手' in second.locator('#action p').inner_text()
        assert second.evaluate("JSON.parse(localStorage.getItem('missing-six.match.v1'))")==solo
        assert not errors,errors
        print('Desktop 1280×900; phone 375×812 and 320×650; horizontally contained.')
        print('Applied custom swaps to both home triangles and verified the new board.')
        print('Three studies each completed after feedback on an incorrect prediction; losing counterline demonstrated.')
        print(f'{len(sample["moves"])} legal moves played through UI including keyboard, pending-die reload, self-capture and finish.')
        print('All replay steps, invalid import, clipboard link, JSON download, clean-session replay, sample and touch move passed.')
        print(f'{len(solo["moves"])} additional legal moves played through the UI; lone stone moved without a die and game ended by elimination.')
        print('Page exceptions:',len(errors))
        browser.close()
finally:
    server.shutdown()
