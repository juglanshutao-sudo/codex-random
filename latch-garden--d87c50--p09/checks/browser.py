"""Play the shipped game with Chromium keyboard/touch input and compare replay images."""
import argparse
import json
import os
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
from solve import ROOT, load_chambers, stats


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


KEYS = {'U': 'ArrowUp', 'D': 'ArrowDown', 'L': 'ArrowLeft', 'R': 'ArrowRight'}
HASH = '''async canvas => {
    const pixels = canvas.getContext('2d').getImageData(0,0,canvas.width,canvas.height).data;
    return Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', pixels)), b => b.toString(16).padStart(2,'0')).join('');
}'''


def board_hash(page, selector='#board'):
    return page.locator(selector).evaluate(HASH)


def assert_families(page, names):
    assert page.locator('#families th').all_text_contents() == names
    assert page.locator('#families canvas').count() == 3 * len(names)


def check_journal(page, frames):
    page.get_by_role('button',name='Study walk',exact=True).click()
    slider = page.get_by_role('slider',name='Recorded step')
    assert slider.input_value() == '0'
    for i, expected in enumerate(frames):
        if i:
            slider.press('ArrowRight')
        assert slider.input_value() == str(i)
        assert board_hash(page,'#study-board') == expected, f'Replay differs at step {i}'
    assert page.locator('#next-stop').is_disabled()
    page.get_by_role('button',name='Back',exact=True).click()


def check_desktop(browser, url, out, routes):
    ctx = browser.new_context(viewport={'width':1440,'height':900},reduced_motion='reduce')
    page = ctx.new_page(); errors = []; failed = []; frame_count = 0
    page.on('pageerror',lambda error: errors.append(str(error)))
    page.on('requestfailed',lambda request: failed.append(request.url))
    page.goto(url); page.wait_for_selector('#board'); page.evaluate('document.fonts.ready')
    page.screenshot(path=out/'desktop.png')
    assert_families(page,['Rose'])
    assert page.locator('#steps').inner_text() == '00'
    page.get_by_role('button',name='Field guide').click()
    page.keyboard.press('ArrowLeft'); page.keyboard.press('Escape')
    assert page.locator('#steps').inner_text() == '00'
    page.keyboard.press('w'); assert 'edge' in page.locator('#notice').inner_text().lower()
    for d in routes[0][:4]: page.keyboard.press(KEYS[d])
    assert page.locator('#notice').inner_text() == 'Rose plate · 1 gate open.'
    before = page.locator('#accessible-state').inner_text()
    assert 'On Rose plate. Rose gates. open at column 7, row 3' in before
    page.reload(); assert page.locator('#accessible-state').inner_text() == before
    page.keyboard.press('z'); assert '1 gate closed' in page.locator('#notice').inner_text()
    assert 'closed at column 7, row 3' in page.locator('#accessible-state').inner_text()
    page.keyboard.press('r'); assert page.locator('#steps').inner_text() == '00'
    for i, route in enumerate(routes):
        frames = [board_hash(page)]
        for d in route:
            page.keyboard.press(KEYS[d]); frames.append(board_hash(page))
        assert page.get_by_role('dialog').is_visible()
        assert page.locator('.clear-count').inner_text().count(str(len(route))) == 2
        check_journal(page,frames); frame_count += len(frames)
        if i == 0:
            page.keyboard.press('Escape'); page.get_by_role('button',name='Clear result').click()
            page.get_by_role('button',name='Play again').click()
            detour = route[:4] + 'RLRL' + route[4:]
            for d in detour: page.keyboard.press(KEYS[d])
            assert page.locator('.metrics td').all_text_contents() == ['18','14','3','1']
            assert page.locator('.clear-count strong').all_text_contents() == ['18','14']
            page.get_by_role('button',name='Study walk',exact=True).click()
            for hit in [4,6,8,18]:
                page.locator('#next-stop').click()
                assert page.locator('#study-range').input_value() == str(hit)
            page.locator('#previous-stop').click(); assert page.locator('#study-range').input_value() == '8'
            page.screenshot(path=out/'journal.png'); page.locator('#leave-study').click()
        if i < len(routes)-1: page.get_by_role('button',name='Next chamber').click()
        else: page.screenshot(path=out/'all-bloom.png'); page.locator('#forward').click()
    assert page.locator('.index-row:not(:disabled)').count() == len(routes)
    page.locator('.index-row').nth(3).click(); assert_families(page,['Rose','Iris'])
    for d in routes[3][:6]: page.keyboard.press(KEYS[d])
    page.screenshot(path=out/'desktop-briar.png')
    live = board_hash(page); saved = page.evaluate('localStorage.getItem("latch-garden-book-v1")')
    page.locator('#index').click(); page.get_by_role('button',name='Study best walk for First Bloom').click()
    page.get_by_role('slider').press('End'); assert page.locator('#study-range').input_value() == '14'
    page.keyboard.press('Escape'); assert board_hash(page) == live
    assert page.evaluate('localStorage.getItem("latch-garden-book-v1")') == saved
    page.reload(); assert board_hash(page) == live
    assert '6 of 6' in page.locator('#progress').inner_text()
    assert page.evaluate('document.documentElement.scrollWidth===innerWidth')
    assert not errors and not failed,(errors,failed)
    ctx.close()
    return dict(cleared_using_keyboard=6,journal_rgba_frames_matched=frame_count,
                detour_observed={'steps':18,'minimum_steps':14,'flips':3,'minimum_flips':1},
                saved_best_study_preserves_live_walk=True, result_reopened=True,
                save_reload_and_undo=True, runtime_errors=errors, failed_requests=failed)


def check_mobile(browser, url, out, routes):
    ctx = browser.new_context(viewport={'width':390,'height':844},device_scale_factor=2,is_mobile=True,has_touch=True)
    page = ctx.new_page(); errors=[]; page.on('pageerror',lambda error:errors.append(str(error)))
    page.goto(url); page.wait_for_selector('#board'); page.screenshot(path=out/'mobile-start.png',scale='css')
    b = page.locator('#board').bounding_box()
    page.touchscreen.tap(b['x']+(53+2*31+15)*b['width']/384,b['y']+(68+4*22+10)*b['height']/236)
    assert page.locator('#steps').inner_text() == '01'
    for i, route in enumerate(routes):
        if i==0:
            for d in route[1:4]: page.locator(f'[data-dir="{d}"]').tap()
            assert page.locator('#notice').inner_text() == 'Rose plate · 1 gate open.'
            page.screenshot(path=out/'mobile.png',scale='css'); page.reload()
            assert page.locator('#steps').inner_text() == '04'
            page.get_by_role('button',name='Undo').tap(); page.locator(f'[data-dir="{route[3]}"]').tap()
            route = route[4:]
        if i==4:
            assert_families(page,['Rose','Iris','Reed'])
            assert page.locator('#dpad').bounding_box()['y']+page.locator('#dpad').bounding_box()['height'] < 844
            page.screenshot(path=out/'mobile-reed.png',scale='css')
        for d in route: page.locator(f'[data-dir="{d}"]').tap()
        assert page.get_by_role('dialog').is_visible()
        if i==0:
            page.get_by_role('button',name='Study walk',exact=True).tap()
            page.locator('#next-stop').tap(); assert page.locator('#study-range').input_value() == '4'
            assert '1 gate open' in page.locator('#study-event').inner_text()
            page.locator('#previous-stop').tap(); assert page.locator('#study-range').input_value() == '0'
            page.locator('#leave-study').tap()
        if i<len(routes)-1: page.get_by_role('button',name='Next chamber').tap()
    assert page.locator('#dialog-title').inner_text()=='The garden blooms.'
    assert page.evaluate('document.documentElement.scrollWidth===innerWidth'); assert not errors
    ctx.close()
    return dict(viewport='390×844',cleared_using_touch=6,tap_stone=True,touch_undo_reload=True,
                three_family_dpad_inside_viewport=True,touch_journal_navigation=True,overflow=False,runtime_errors=errors)


if __name__ == '__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--out',type=Path,default=ROOT/'evidence'/'final')
    out=parser.parse_args().out.resolve(); out.mkdir(parents=True,exist_ok=True)
    routes=[stats(c['rows'])['route'] for c in load_chambers()]
    with ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=ROOT.parent)) as server:
        threading.Thread(target=server.serve_forever,daemon=True).start()
        url=f'http://127.0.0.1:{server.server_port}/{ROOT.name}/'
        with sync_playwright() as p:
            browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox'])
            report={'browser':browser.version,'desktop':check_desktop(browser,url,out,routes),'mobile':check_mobile(browser,url,out,routes)}
            browser.close()
        server.shutdown()
    (out/'browser.json').write_text(json.dumps(report,indent=2)+'\n'); print(json.dumps(report,indent=2))
