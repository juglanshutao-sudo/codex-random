"""Read-only-on-disk Chromium regression for two sequential stale-tab storage losses."""
from argparse import ArgumentParser
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import json
import os

from playwright.sync_api import sync_playwright, expect

CANTILEVER = 'cantilever-club--f33702--p11'
MUSEUM = 'museum-of-loans--993475da--p09'
PAUSE = 'cantilever.club.session.1'
MEDALS = 'cantilever.club.stamps.1'
SEASON = 'museum-of-loans.993475da.v1'
MOVE_117 = [[0, 16, -1], [1, 4, -1]]
JAN_KEEP = [[None, None]]


def storage(page, *keys):
    return page.evaluate('(keys) => keys.map(k => localStorage.getItem(k))', list(keys))


def cantilever(url, ctx, errors):
    def new_page():
        page = ctx.new_page()
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.goto(url + CANTILEVER + '/index.html')
        expect(page.locator('#scene .settled').first).to_be_visible()
        return page

    a, b = new_page(), new_page()
    expect(a.locator('#count')).to_have_text('0')
    expect(b.locator('#count')).to_have_text('0')
    for _ in range(4):
        a.locator('#right').click()
    expect(a.locator('#offset')).to_have_text('+16 cm')
    a.locator('#lower').click()
    expect(a.locator('#reach')).to_have_text('30')
    a.locator('[data-slot="1"]').click()
    # Same-tab preview persistence is a backwards compatibility control.
    a.reload()
    expect(a.locator('#count')).to_have_text('1')
    expect(a.locator('[data-slot="1"]')).to_have_attribute('aria-pressed', 'true')
    a.locator('#lower').click()
    expect(a.locator('#terminal')).to_contain_text('78 points')
    expect(a.locator('#reach')).to_have_text('38')
    before = storage(a, PAUSE, MEDALS)
    rec, stamps = (json.loads(s) for s in before)
    assert rec['record']['moves'] == MOVE_117 and stamps['0:117'] == 78, before

    # Exact fixture import through the public control plus frame navigation are read-only.
    a.locator('#contracts').click()
    fixture = {'v': 1, 'site': 0, 'seed': 117, 'moves': MOVE_117}
    a.locator('#file').set_input_files({'name': 'north-quay.json', 'mimeType': 'application/json',
                                       'buffer': json.dumps(fixture).encode('utf-8')})
    expect(a.locator('#terminal')).to_contain_text('Frame 0 of 2')
    a.locator('#next').click()
    a.locator('#next').click()
    expect(a.locator('#terminal')).to_contain_text('Frame 2 of 2')
    expect(a.locator('#terminal')).to_contain_text('78 points')
    expect(a.locator('#reach')).to_have_text('38')
    a.locator('#exit').click()
    assert storage(a, PAUSE, MEDALS) == before, 'Replay mutated the live record/medal'

    # After A wins, B merely changes the planned offset. No lowering, restart, or export in B.
    # A candidate which eagerly syncs B to the completed run may legitimately disable this button.
    b_click = b.locator('#right').is_enabled()
    if b_click:
        b.locator('#right').click()
    after = storage(a, PAUSE, MEDALS)
    c = new_page()
    fresh_text = c.locator('#count').inner_text()
    fresh_medal = json.loads(storage(c, MEDALS)[0]).get('0:117')
    progress = json.loads(after[0])['record']['moves']
    if b_click and progress == [] and fresh_text == '0' and fresh_medal is None:
        state = 'red'
    elif progress == MOVE_117 and fresh_text == '2' and fresh_medal == 78:
        state = 'green'
        # Explicit restart still works and keeps the durable medal.
        c.locator('#restart').click()
        c.locator('#again').click()
        c.reload()
        expect(c.locator('#count')).to_have_text('0')
        assert json.loads(storage(c, MEDALS)[0]).get('0:117') == 78
    else:
        raise AssertionError(('unexpected Cantilever state', b_click, progress, fresh_text, fresh_medal))
    return {'state': state, 'stale_preview_clicked': b_click, 'expected_lifts': 2,
            'fresh_lifts': int(fresh_text), 'fresh_medal': fresh_medal}


def museum(url, ctx, errors):
    def new_page():
        page = ctx.new_page()
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.goto(url + MUSEUM + '/index.html?seed=0')
        expect(page.locator('#edition-num')).to_have_text('0000')
        return page

    a, b = new_page(), new_page()
    expect(a.locator('#month-name')).to_have_text('January')
    expect(b.locator('#month-name')).to_have_text('January')
    a.locator('#pass').click()
    a.locator('#commit').click()
    expect(a.locator('#month-name')).to_have_text('February')
    expect(a.locator('#total')).to_have_text('5')
    a.locator('[data-choice="1"]').click()
    a.locator('[data-pos="0"]').click()

    def expect_forecast():
        a.locator('.compare-link').click()
        rows = a.locator('.forecast tbody tr').evaluate_all('rs=>rs.map(r=>Array.from(r.cells,c=>c.textContent))')
        assert rows == [['February','5','3','-2'], ['March','5','5','+0'], ['April','1','5','+4']], rows
        assert a.locator('.forecast tfoot').inner_text().split() == ['Total', '11', '13', '+2']
        a.get_by_role('button', name='Back to the wall').click()

    before = storage(a, SEASON)
    expect_forecast()
    assert storage(a, SEASON) == before, 'Comparison open/close mutated the live record'
    # Same-month draft survives ordinary reload, including candidate stale-write prevention.
    a.reload()
    expect_forecast()
    assert json.loads(storage(a, SEASON)[0])['season']['moves'] == JAN_KEEP
    # B chooses a loan only. No slot or exhibition is committed.
    b.locator('[data-choice="1"]').click()
    progress = json.loads(storage(a, SEASON)[0])['season']['moves']
    c = new_page()
    fresh_month, fresh_total = (c.locator(sel).inner_text() for sel in ('#month-name', '#total'))
    if progress == [] and (fresh_month, fresh_total) == ('January', '0'):
        state = 'red'
    elif progress == JAN_KEEP and (fresh_month, fresh_total) == ('February', '5'):
        state = 'green'
        # Confirmed real February commit still works. Don't depend on stale B's selected offer.
        c.locator('[data-choice="1"]').click()
        c.locator('[data-pos="0"]').click()
        c.locator('#commit').click()
        c.reload()
        expect(c.locator('#month-name')).to_have_text('March')
        expect(c.locator('#total')).to_have_text('8')
        assert len(json.loads(storage(c, SEASON)[0])['season']['moves']) == 2
    else:
        raise AssertionError(('unexpected Museum state', progress, fresh_month, fresh_total))
    return {'state': state, 'expected_month': 'February', 'fresh_month': fresh_month,
            'fresh_prestige': int(fresh_total)}


def main():
    ap = ArgumentParser()
    ap.add_argument('checkout', type=Path, help='A complete baseline or candidate checkout (not modified)')
    ap.add_argument('--expect', choices=('red', 'green'), required=True)
    ap.add_argument('--project', choices=('cantilever', 'museum', 'both'), default='both')
    ap.add_argument('--chromium', default=os.getenv('CHROMIUM') or os.getenv('CHROMIUM_PATH'))
    args = ap.parse_args()
    projects = [(key, path, fn) for key, path, fn in (
        ('cantilever', CANTILEVER, cantilever), ('museum', MUSEUM, museum))
        if args.project in (key, 'both')]
    for _, path, _ in projects:
        assert (args.checkout / path / 'index.html').is_file(), f'Missing complete checkout: {path}'
    class Quiet(SimpleHTTPRequestHandler):
        def log_message(self, *_):
            pass
    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=args.checkout.resolve()))
    Thread(target=server.serve_forever, daemon=True).start()
    url = f'http://127.0.0.1:{server.server_port}/'
    report = {}
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=args.chromium, args=['--no-sandbox'])
            report['chromium'] = browser.version
            for name, _, fn in projects:
                errors = []
                ctx = browser.new_context(viewport={'width': 1440, 'height': 960}, reduced_motion='reduce')
                ctx.set_default_timeout(5000)
                report[name] = fn(url, ctx, errors)
                assert not errors, (name, errors)
                assert report[name]['state'] == args.expect, (name, report)
                ctx.close()
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
