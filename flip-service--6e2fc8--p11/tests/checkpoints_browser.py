"""Test checkpoint writes from two real Chromium tabs sharing one origin."""
import argparse
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
import re
from threading import Thread

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
LEGACY_KEY = 'flip-service.diner.v1'
KEY = 'flip-service.diner.v2'


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


@contextmanager
def serve(root):
    handler = partial(QuietHandler, directory=root)
    with ThreadingHTTPServer(('127.0.0.1', 0), handler) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f'http://127.0.0.1:{server.server_port}/'
        finally:
            server.shutdown()
            thread.join()


def load(page, url):
    page.goto(url)
    expect(page.locator('.dish-row').first).to_be_visible()


def see(page, number, moves):
    expect(page.locator('#number')).to_have_text(f'N° {number:03d}')
    history = ' → '.join(map(str, moves)) if moves else '等待第一翻'
    expect(page.locator('#history')).to_have_text(history)


def read(page, key=KEY):
    return page.evaluate('(key) => JSON.parse(localStorage.getItem(key))', key)


def stored(page, key=KEY):
    value = read(page, key)
    return (value['number'], value['moves']) if value else None


def play(page, *moves):
    for depth in moves:
        page.locator('.dish-row').nth(depth - 1).click()


def suppress_notifications(page):
    # The storage event is asynchronous. Deliberately deliver a stale command before
    # the notification to exercise the in-lock read, using real storage and locks.
    page.add_init_script("addEventListener('storage', e => e.stopImmediatePropagation(), true)")


def check_conflict(page):
    expect(page.locator('#resume-save')).to_be_visible()
    expect(page.locator('#save-message')).to_contain_text(re.compile('存档|进度|订单|标签'))


def fresh_tab(context, url, number, moves):
    page = context.new_page()
    load(page, url)
    see(page, number, moves)
    page.close()


def baseline_witness(browser, url, cross_order):
    """Only available via --baseline; succeeds when the original regressions recur."""
    with browser.new_context() as context:
        a, b = context.new_page(), context.new_page()
        load(a, url)
        load(b, url)
        if cross_order:
            play(a, 1, 2, 3)
            a.locator('#advance').click()
            winner, regression = (2, []), (1, [2])
        else:
            play(a, 1, 2)
            winner, regression = (1, [1, 2]), (1, [4])
        see(a, *winner)
        assert stored(a, LEGACY_KEY) == winner
        b.keyboard.press(str(regression[1][0]))
        a.reload()
        see(a, *regression)
        assert stored(a, LEGACY_KEY) == regression
        print(f'REPRODUCED V3: {winner} overwritten by {regression}; reload confirms loss.')


def stale(browser, url, action, cross_order, *, delayed=True):
    with browser.new_context() as context:
        a, b = context.new_page(), context.new_page()
        load(a, url)
        prefix = [1] if action in ('undo', 'retry') else []
        if prefix:
            play(a, *prefix)
            see(a, 1, prefix)
        if delayed:
            suppress_notifications(b)
        load(b, url)
        see(b, 1, prefix)
        remaining = [1, 2, 3] if cross_order else [1, 2]
        play(a, *remaining[len(prefix):])
        if cross_order:
            a.locator('#advance').click()
        winner = (2, []) if cross_order else (1, [1, 2])
        see(a, *winner)
        assert stored(a) == winner
        original = read(a)
        # The actual keyboard/button routes must reject stale mutations. With normal
        # notifications the UI may already have frozen all its mutation controls.
        if delayed or action == 'flip':
            if action == 'flip':
                b.keyboard.press('2' if cross_order else '4')
            elif action == 'undo':
                b.keyboard.press('u')
            else:
                b.locator('#retry').click()
        check_conflict(b)
        assert read(b) == original
        fresh_tab(context, url, *winner)
        b.locator('#resume-save').click()
        see(b, *winner)
        expect(b.locator('#resume-save')).to_be_hidden()
        assert read(b) == original
        # Acknowledging the conflict must not replay the discarded stale input.
        play(b, 1)
        see(b, winner[0], winner[1] + [1])
        fresh_tab(context, url, winner[0], winner[1] + [1])
        mode = 'notification withheld' if delayed else 'normal notifications'
        print(f'PASS stale {action}, {mode}: preserved {winner}; recovery and first new flip survived reload.')


def hold_lock(page):
    page.evaluate("""key => new Promise(entered => {
        navigator.locks.request(key, () => new Promise(release => {
            window.releaseTestLock = release;
            entered();
        }));
    })""", KEY)


def wait_queue(page, count):
    page.wait_for_function("""async ([key,n]) =>
        (await navigator.locks.query()).pending.filter(l => l.name === key).length === n""", arg=[KEY, count])


def finish_queue(page):
    page.evaluate('window.releaseTestLock()')
    # FIFO barrier: the two app callbacks complete before we inspect storage.
    page.evaluate('key => navigator.locks.request(key, () => {})', KEY)


def queued_writers(browser, url):
    with browser.new_context() as context:
        a, b = context.new_page(), context.new_page()
        suppress_notifications(a)
        suppress_notifications(b)
        load(a, url)
        load(b, url)
        # Both tabs have the very same checkpoint. Hold the genuine origin lock
        # until Chromium reports two pending write requests. Neither app saw a write.
        hold_lock(a)
        a.keyboard.press('1')
        wait_queue(a, 1)
        b.keyboard.press('4')
        wait_queue(a, 2)
        finish_queue(a)
        see(a, 1, [1])
        check_conflict(b)
        b.locator('#resume-save').click()
        see(b, 1, [1])
        fresh_tab(context, url, 1, [1])
        print('PASS simultaneous divergent writes: Chromium reported two queued lock requests; [1] persisted and [4] was rejected.')


def queued_old_ticket(browser, url):
    with browser.new_context() as context:
        a = context.new_page()
        load(a, url)
        play(a, 1, 2, 3)
        expect(a.locator('#advance')).to_be_visible()
        hold_lock(a)
        a.locator('#advance').click()
        wait_queue(a, 1)
        a.keyboard.press('2')
        wait_queue(a, 2)
        finish_queue(a)
        see(a, 2, [])
        assert stored(a) == (2, [])
        play(a, 2)
        see(a, 2, [2])
        fresh_tab(context, url, 2, [2])
        print('PASS queued input on solved order: advance + 2 under lock resumed order 2 empty; only the later new flip persisted.')


def legacy(browser, url):
    with browser.new_context() as context:
        old, updated = context.new_page(), context.new_page()
        # Start on a non-game URL at the same origin to model the V3 key before
        # any V4 startup. That legacy writer remains present after migration.
        old.goto(url + 'engine.mjs')
        old.evaluate("(key) => localStorage.setItem(key, JSON.stringify({number:4,moves:[5,5]}))", LEGACY_KEY)
        load(updated, url)
        see(updated, 4, [5, 5])
        updated.keyboard.press('u')
        see(updated, 4, [5])
        saved = read(updated)
        assert stored(updated) == (4, [5]) and 'revision' in saved
        old.evaluate("(key) => localStorage.setItem(key, JSON.stringify({number:1,moves:[4]}))", LEGACY_KEY)
        updated.reload()
        see(updated, 4, [5])
        assert read(updated) == saved
        print('PASS legacy: restored V3 order 4 [5,5], undo persisted [5]; subsequent V3 key write could not replace V4.')


def volatile(browser, url, failure, init_script, *, prior=None):
    with browser.new_context() as context:
        observer = context.new_page()
        observer.goto(url + 'engine.mjs')
        if prior:
            observer.evaluate("([key,value]) => localStorage.setItem(key, JSON.stringify(value))", [KEY, prior])
        page = context.new_page()
        page.add_init_script(init_script)
        load(page, url)
        initial = prior['moves'] if prior else []
        see(page, 1, initial)
        play(page, 2 if initial else 1)
        see(page, 1, initial + ([2] if initial else [1]))
        expect(page.locator('#save-message')).to_contain_text(re.compile('本页|此页|当前页'))
        page.keyboard.press('u')
        see(page, 1, initial)
        page.locator('#replay').click()
        page.locator('#next').click()
        page.locator('#leave').click()
        see(page, 1, initial)
        play(page, *[1, 2, 3][len(initial):])
        expect(page.locator('#advance')).to_be_visible()
        with page.expect_download() as download:
            page.locator('#export').click()
        assert download.value.suggested_filename == 'flip-service-1.json'
        assert read(observer) == prior and read(observer, LEGACY_KEY) is None
        page.reload()
        see(page, 1, initial)
        print(f'PASS {failure}: page-only play, undo, replay and export; shared storage unchanged; reload restored order 1 {initial}.')


def run(root, baseline):
    with serve(root) as url, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get('CHROMIUM', '/usr/bin/chromium'),
                                     args=['--no-sandbox', '--disable-dev-shm-usage'])
        print('Chromium', browser.version, flush=True)
        if baseline:
            baseline_witness(browser, url, True)
            baseline_witness(browser, url, False)
        else:
            for cross in (True, False):
                stale(browser, url, 'flip', cross, delayed=False)
                for action in ('flip', 'undo', 'retry'):
                    stale(browser, url, action, cross)
            queued_writers(browser, url)
            queued_old_ticket(browser, url)
            legacy(browser, url)
            volatile(browser, url, 'storage read denied',
                     """Storage.prototype.getItem = () => { throw new DOMException('Denied', 'SecurityError'); }""")
            volatile(browser, url, 'storage write denied',
                     """Storage.prototype.setItem = () => { throw new DOMException('Full', 'QuotaExceededError'); }""",
                     prior={'number': 1, 'moves': [1], 'revision': 'seed-before-quota'})
            volatile(browser, url, 'Web Locks unavailable',
                     """Object.defineProperty(navigator, 'locks', {value:undefined})""")
        browser.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT, help='Static directory to serve.')
    parser.add_argument('--baseline', action='store_true',
                        help='Witness both old bugs against a V3 checkout given via --root.')
    args = parser.parse_args()
    run(args.root, args.baseline)
