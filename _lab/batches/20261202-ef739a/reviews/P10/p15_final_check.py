"""Inspect all five study choices and play through the normal HTTP board."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import sys
from threading import Thread
from playwright.sync_api import sync_playwright


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


src = Path(sys.argv[1]).resolve()
with ThreadingHTTPServer(('127.0.0.1',0), partial(Quiet, directory=str(src))) as web, sync_playwright() as pw:
    Thread(target=web.serve_forever, daemon=True).start()
    browser = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
    page = browser.new_page(viewport={'width':1280,'height':860})
    page.goto(f'http://127.0.0.1:{web.server_port}/')
    loc = page.locator
    focus = lambda: page.evaluate('document.activeElement.id')
    def point(coord):
        return loc('button.point[aria-label^="'+coord+' "]')
    def load(study):
        loc('#newgame').click()
        loc('#scenario').select_option(study)
        loc('#begin').click()
    load('leap')
    prompt = loc('#instruction').inner_text()
    assert '跳' in prompt and '羊' in prompt
    point('A2').press('Enter')
    assert '可跳吃' in point('A4').get_attribute('aria-label')
    point('A4').press('Enter')
    assert loc('#who').inner_text() == '山虎胜'
    loc('#replay').press('Enter')
    assert focus() == 'scrub'
    page.keyboard.press('Home')
    assert loc('#taken').inner_text() == '4 / 5'
    page.keyboard.press('End')
    assert loc('#taken').inner_text() == '5 / 5'
    loc('#live').press('Enter')
    assert focus() == 'replay'
    print('Tiger prompt:', prompt, 'keyboard focus scrub→replay. Home/End verified')
    load('branch')
    loc('#guide-open').press('Enter')
    assert focus() == 'guide-first'
    first = loc('#guide-first')
    first_moves = first.locator('option').all_text_contents()
    assert len(first_moves) == 5
    forced = []
    for label in first_moves:
        first.select_option(label=label)
        replies = loc('#guide-reply')
        reply_labels = replies.locator('option').all_text_contents()
        sizes = []
        for reply in reply_labels:
            replies.select_option(label=reply)
            finish = loc('#guide-finish')
            options = finish.locator('option').all_text_contents()
            sizes.append(len(options))
            for option in options:
                finish.select_option(label=option)
                assert loc('#who').inner_text() == '山虎胜'
                assert loc('#taken').inner_text() == '5 / 5'
        print(label, 'defenses', len(sizes), 'saving defenses', sizes.count(0), 'winning continuations', sum(sizes))
        if min(sizes) > 0:
            forced.append(label)
            assert (len(sizes),sum(sizes)) == (10,13)
    assert forced == ['C2 → C3']
    # Recreate the photographed branch in the real UI, including stepping to its displayed position.
    first.select_option(label='C2 → C3')
    loc('#guide-reply').select_option(label='D4 → C4')
    assert loc('#guide-count').inner_text() == '第 2 / 3 手'
    assert 'D4 → C4' in loc('#latest').inner_text()
    assert 'A2 → C2（跳吃 B2）' in loc('#guide-finish option').all_text_contents()
    loc('#guide-prev').click()
    loc('#guide-next').click()
    loc('#guide-next').click()
    assert loc('#who').inner_text() == '山虎胜'
    loc('#guide-exit').press('Enter')
    assert focus() == 'guide-open'
    assert '第 0 手' in loc('#board-state').inner_text()
    point('C2').click()
    point('C3').click()
    page.wait_for_function("document.querySelector('#board-state').innerText.includes('第 2 手')")
    for tiger in loc('button.point[aria-label$=" 山虎"]').all():
        tiger.click()
        jumps = loc('button.point[aria-label$=" 可跳吃"]')
        if jumps.count():
            jumps.first.click()
            break
    assert loc('#who').inner_text() == '山虎胜'
    print('Photographed state verified; live game', loc('#latest').inner_text(), loc('#taken').inner_text())
    browser.close()
    web.shutdown()
