"""Regression for mode changes on stale tabs, using Chromium's actual shared storage."""
import functools
import os
import shutil
import threading
from http.server import ThreadingHTTPServer

from playwright.sync_api import sync_playwright

from browser import Quiet, ROOT, SAVED
from verify import actions

OPENING = [31, 24, 18]
COMPACT = '.B..B.' + '.' * 24 + '.W..W.'
PIECES = {'空格': '.', '箭墙': '#', '白后': 'W', '黑后': 'B'}


def open_tabs(browser, url, count):
    ctx = browser.new_context()
    # Only control time to inspect the position on both sides of the 280 ms reply.
    ctx.clock.install(time='2026-01-01T00:00:00Z')
    ctx.clock.pause_at('2026-01-01T00:01:00Z')
    pages = [ctx.new_page() for _ in range(count)]
    for page in pages:
        page.goto(url)
        assert page.input_value('#opponent') == 'local'
    return ctx, pages


def saved(page):
    return page.evaluate('key => JSON.parse(localStorage.getItem(key))', SAVED)


def white_move(page):
    for cell in OPENING:
        page.click(f'[data-i="{cell}"]')


def check_position(page, mode, cursor, history):
    expected = {'format': 'chamber-arrows/1', 'id': 'compact', 'mode': mode,
                'cursor': cursor, 'history': history}
    assert saved(page) == expected, saved(page)
    assert page.input_value('#opponent') == mode
    assert page.inner_text('#logCount') == f'{cursor} / {len(history)} 手'
    # Derive the board from an independent Python movement oracle, then compare
    # all 36 displayed cells. This also rejects an illegal or duplicated reply.
    board = COMPACT
    for ply, move in enumerate(history[:cursor]):
        board = actions(board, 'W' if ply % 2 == 0 else 'B')[tuple(move)]
    labels = page.locator('#board button').evaluate_all(
        'cells => cells.map(cell => cell.getAttribute("aria-label").split(" ")[1])')
    assert ''.join(PIECES[label] for label in labels) == board
    assert page.inner_text('#turn') == ('黑方走棋' if cursor % 2 else '白方走棋')


def stale_mode_switch(browser, url):
    ctx, (a, b, c) = open_tabs(browser, url, 3)
    white_move(a)
    check_position(a, 'local', 1, [OPENING])
    assert b.inner_text('#logCount') == '0 / 0 手'
    b.select_option('#opponent', 'bot')
    check_position(b, 'bot', 1, [OPENING])
    assert '正在选择' in b.inner_text('#instruction')
    c.reload()
    check_position(c, 'bot', 1, [OPENING])
    assert '正在选择' in c.inner_text('#instruction')
    ctx.clock.run_for(1000)
    history = saved(c)['history']
    assert len(history) == 2 and history[0] == OPENING
    c.reload()
    check_position(c, 'bot', 2, history)
    print('A/B/C: preserved cursor 1 and board; exactly one legal black reply:', history)
    ctx.close()


def cursor_and_redo(browser, url):
    ctx, (a, b) = open_tabs(browser, url, 2)
    white_move(a)
    a.select_option('#opponent', 'bot')
    ctx.clock.run_for(1000)
    history = saved(a)['history']
    check_position(a, 'bot', 2, history)
    a.select_option('#opponent', 'local')
    a.click('#undo')
    check_position(a, 'local', 1, history)
    b.select_option('#opponent', 'bot')
    ctx.clock.run_for(1000)
    check_position(b, 'bot', 1, history)
    assert b.locator('#botStep').is_visible() and b.locator('#redo').is_enabled()
    b.reload()
    check_position(b, 'bot', 1, history)
    b.click('#redo')
    check_position(b, 'bot', 2, history)
    b.click('#undo')
    b.click('#botStep')
    check_position(b, 'bot', 2, history)
    print('Rewound 1/2: suffix kept, bot paused across reload; redo, undo and manual reply passed')
    ctx.close()


def cancel_queued_reply(browser, url):
    ctx, (a, b) = open_tabs(browser, url, 2)
    # Reload A while B's reply is pending, then switch A back to local.
    b.select_option('#opponent', 'bot')
    white_move(b)
    a.reload()
    a.select_option('#opponent', 'local')
    ctx.clock.run_for(1000)
    check_position(b, 'local', 1, [OPENING])
    a.reload()
    check_position(a, 'local', 1, [OPENING])
    print('Remote bot -> local while queued: black move cancelled; both tabs retained 1/1')
    ctx.close()


def single_tab(browser, url):
    ctx, (page,) = open_tabs(browser, url, 1)
    page.select_option('#opponent', 'bot')
    white_move(page)
    page.click('#undo')
    ctx.clock.run_for(1000)
    check_position(page, 'bot', 0, [OPENING])
    page.click('#redo')
    check_position(page, 'bot', 1, [OPENING])
    assert page.locator('#botStep').is_visible()
    page.click('#botStep')
    history = saved(page)['history']
    assert len(history) == 2 and history[0] == OPENING
    page.click('#undo')
    page.reload()
    check_position(page, 'bot', 1, history)
    page.click('#redo')
    check_position(page, 'bot', 2, history)
    print('Single tab: undo cancelled queued bot; redo paused, manual reply, reload and redo passed')
    ctx.close()


if __name__ == '__main__':
    with ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=ROOT)) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        url = f'http://127.0.0.1:{server.server_port}/'
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=os.getenv('CHROMIUM_BIN') or shutil.which('chromium'))
            print('Chromium', browser.version, flush=True)
            stale_mode_switch(browser, url)
            cursor_and_redo(browser, url)
            cancel_queued_reply(browser, url)
            single_tab(browser, url)
            browser.close()
        server.shutdown()
