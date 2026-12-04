"""Reproduce a stale preference write with real same-origin Chromium tabs."""
import argparse
import hashlib
import json
import shutil
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright


FLIGHT = 'cloudmark.rally.flight.v1'
PROJECT = Path(__file__).resolve().parents[1]


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def tab(context, url):
    page = context.new_page()
    page.goto(url)
    return page


def view(page):
    stored = page.evaluate('(key) => JSON.parse(localStorage.getItem(key))', FLIGHT)
    return {
        'flight': {k: stored.get(k) for k in ('seed', 'actions', 'practice', 'best')} if stored else None,
        'beat': page.locator('#lognum').inner_text(),
        'status': page.locator('#status').inner_text(),
        'forecast': page.locator('#forecast').get_attribute('aria-pressed') == 'true',
    }


def move(page, action):
    page.locator('#circle' if action == 6 else f'[data-action="{action}"]').click()


def stale_toggle(context, url, route, practice, screenshot):
    a, b = tab(context, url), tab(context, url)
    assert view(b)['beat'] == '00 拍'
    for action in (route if practice else [6]):
        move(a, action)
    if practice:
        a.locator('#replay').click()
        a.locator('#circle').click()
        a.locator('#fork').click()
        move(a, 5)
    current = view(a)
    assert current['flight'] == {
        'seed': 9, 'actions': route if practice else [6],
        'practice': {'from': 1, 'suffix': [5]} if practice else None,
        'best': {'9': 12} if practice else {},
    }
    assert current['beat'] == ('02 拍' if practice else '01 拍')
    saved = a.evaluate('(key) => localStorage.getItem(key)', FLIGHT)
    b.locator('#forecast').click()
    c = tab(context, url)
    fresh = view(c)
    same_flight = c.evaluate('(key) => localStorage.getItem(key)', FLIGHT) == saved
    if screenshot and not practice:
        c.screenshot(path=screenshot)
    a.reload()
    reloaded = view(a)
    print(json.dumps({'A before toggle': current, 'C new': fresh, 'A reload': reloaded,
                      'flight record byte-identical': same_flight}, ensure_ascii=False))
    expected = {**current, 'forecast': False}
    assert fresh == reloaded == expected, 'stale B toggled forecast; fresh/reloaded flight differs'
    assert same_flight, 'preference toggle rewrote the flight record'


def preference_first(context, url):
    a, b = tab(context, url), tab(context, url)
    b.locator('#forecast').click()
    c = tab(context, url)
    before = view(c)
    move(a, 6)
    c.reload()
    after = view(c)
    print(json.dumps({'C after toggle': before, 'C after A flies': after}, ensure_ascii=False))
    assert not before['forecast'] and before['beat'] == '00 拍'
    assert not after['forecast'], 'flight save reverted the preference'
    assert after['flight']['actions'] == [6] and after['beat'] == '01 拍'


def legacy(context, url):
    a = tab(context, url)
    record = {'seed': 9, 'actions': [6], 'practice': None, 'best': {}, 'forecast': False}
    a.evaluate('([key, data]) => localStorage.setItem(key, JSON.stringify(data))', [FLIGHT, record])
    a.reload()
    assert not view(a)['forecast'] and view(a)['beat'] == '01 拍'
    move(a, 6)
    a.reload()
    assert not view(a)['forecast'] and view(a)['beat'] == '02 拍'
    a.locator('#forecast').click()
    c = tab(context, url)
    result = view(c)
    print(json.dumps({'legacy after move, reload and re-enable': result}, ensure_ascii=False))
    assert result['forecast'] and result['flight']['actions'] == [6, 6]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=PROJECT, help='project tree to serve')
    parser.add_argument('--screenshot', type=Path, help='capture fresh C in the one-beat example')
    opts = parser.parse_args()
    source = (opts.root / 'ui.js').read_bytes()
    blob = hashlib.sha1(b'blob ' + str(len(source)).encode() + b'\0' + source).hexdigest()
    route = json.loads((opts.root / 'evidence/v0-courses.json').read_text())[8]['route']
    handler = partial(QuietHandler, directory=str(opts.root))
    failures = 0
    with ThreadingHTTPServer(('127.0.0.1', 0), handler) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever, daemon=True).start()
        url = f'http://127.0.0.1:{server.server_port}/'
        browser = pw.chromium.launch(executable_path=shutil.which('chromium'), args=['--no-sandbox'])
        print('Chromium', browser.version, '| ui.js Git blob', blob)
        cases = [('official', stale_toggle, (route, False, opts.screenshot)),
                 ('practice and best', stale_toggle, (route, True, None)),
                 ('preference first, then flight', preference_first, ()),
                 ('v1 save and ordinary reload', legacy, ())]
        for name, run, args in cases:
            context = browser.new_context(viewport={'width': 1120, 'height': 870})
            try:
                run(context, url, *args)
            except AssertionError as error:
                failures += 1
                print('FAIL', name, str(error))
            else:
                print('PASS', name)
            finally:
                context.close()
        browser.close()
        server.shutdown()
    print(f'{len(cases) - failures}/{len(cases)} passed')
    return int(bool(failures))


if __name__ == '__main__':
    raise SystemExit(main())
