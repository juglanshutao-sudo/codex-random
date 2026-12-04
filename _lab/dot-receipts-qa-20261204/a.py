"""Independent Chromium receipts: exactly three scoped original V3 projects."""
import argparse
from functools import partial
from hashlib import sha256
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
from threading import Thread

from playwright.sync_api import expect, sync_playwright


PROJECTS = {
    'salt-cairn': 'salt-cairn--68f0cdf3--p11',
    'button-ice': 'projects/button-ice--a77c75db--p09',
    'bearoff': 'bearoff-club--deda--p09',
}
SALT_KEY = 'salt-cairn.shift.v1'
ICE_KEY = 'button-ice.match.v1'
BEAROFF_KEY = 'bearoff.club.match.v1'
WRITE_COUNTER = """
(() => {
  const fn = Storage.prototype.setItem;
  const local = window.localStorage;
  const writes = [];
  window.__receiptStorageWrites = writes;
  Storage.prototype.setItem = function(key, value) {
    if (this === local) writes.push([String(key), String(value)]);
    return fn.apply(this, arguments);
  };
})();
"""


def watch_page(context, url, errors):
    page = context.new_page()
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.goto(url)
    return page


def raw(page, key):
    return page.evaluate('k => localStorage.getItem(k)', key)


def count(page, key):
    return page.evaluate('k => window.__receiptStorageWrites.filter(row => row[0] === k).length', key)


def parsed(page, key):
    return json.loads(raw(page, key))


def salt_cairn(context, url, directory, errors):
    a = watch_page(context, url, errors)
    expect(a.locator('#seedText')).to_have_text('SEED / FIELD-06')
    a.keyboard.press('3')  # First tide die index 2 has six pips.
    expect(a.locator('#guide')).to_contain_text('已选 6 点')
    expect(a.locator('[data-pool="0"]')).to_contain_text('可交 A1')
    a.keyboard.press('a')  # Snow pool.
    expect(a.locator('[data-ship="0"]')).to_contain_text('奖 2')
    a.locator('[data-ship="0"]').click()
    expect(a.locator('#bar .stat').nth(1)).to_contain_text('13')
    assert parsed(a, SALT_KEY)['actions'] == [['place', 2, 0], ['ship', 0]]
    checkpoint = raw(a, SALT_KEY)
    a.reload()
    expect(a.locator('#bar .stat').nth(1)).to_contain_text('13')
    assert raw(a, SALT_KEY) == checkpoint and count(a, SALT_KEY) == 0

    # Load the exact shipped sample via public file input and explicitly confirm replacement.
    fixture_path = directory / 'evidence/sample-shift.json'
    fixture = json.loads(fixture_path.read_bytes())
    assert fixture['seed'] == 'FIELD-06' and len(fixture['actions']) == 32
    a.locator('#archive').click()
    a.locator('#importer').set_input_files(fixture_path)
    expect(a.locator('#importInfo')).to_contain_text('共 32 步')
    assert raw(a, SALT_KEY) == checkpoint and count(a, SALT_KEY) == 0
    a.locator('[data-ui="confirmImport"]').click()
    expect(a.locator('[data-ui="receipt"]')).to_be_visible()
    assert parsed(a, SALT_KEY) == fixture and count(a, SALT_KEY) == 1
    archive = raw(a, SALT_KEY)
    a.locator('[data-ui="receipt"]').click()
    expect(a.locator('.recap')).to_contain_text('交付 8 / 8 单')
    expect(a.locator('.recap')).to_contain_text('140 工分')
    a.locator('[data-ui="playback"]').click()
    for i in range(1, 33):
        a.locator('[data-ui="next"]').click()
        expect(a.locator('#dialogContent > p').first).to_contain_text(f'第 {i} / 32 步')
    expect(a.locator('#dialogContent')).to_contain_text('140 工分')
    assert raw(a, SALT_KEY) == archive and count(a, SALT_KEY) == 1
    a.locator('#close').click()
    expect(a.locator('#dialog')).to_be_hidden()
    b = watch_page(context, url, errors)
    expect(b.locator('#bar .stat').nth(1)).to_contain_text('140')
    assert raw(b, SALT_KEY) == archive and count(b, SALT_KEY) == 0
    return {'seed': fixture['seed'], 'first_ship_points': 13, 'sample_steps': 32,
            'orders': 8, 'score': 140, 'replay_writes': 0, 'fresh_page_writes': 0}


def button_ice(context, url, directory, errors):
    # Repeatable 12-shot deterministic engine fixture from shipped tests/engine.mjs.
    fixture = {'ruleset': 'button-ice-1', 'advanced': True, 'shots': [
        dict(zip(('angle', 'power', 'spin'), shot)) for shot in [
            (0,42,0),(0,100,0),(4,46,0),(3,64,0),(-6,64,0),(4,39,-1),
            (0,43,0),(0,42,0),(2,83,0),(4,46,0),(0,43,0),(-6,64,0),
        ]]}
    page = watch_page(context, url, errors)
    expect(page.locator('#ctlTitle')).to_have_text('你的投壶')
    page.locator('#file').set_input_files({'name':'button-ice-receipt.json',
        'mimeType':'application/json', 'buffer':json.dumps(fixture).encode('utf-8')})
    expect(page.locator('#ctlTitle')).to_have_text('比赛结束')
    assert parsed(page, ICE_KEY) == fixture and count(page, ICE_KEY) == 1
    expect(page.locator('#redScore')).to_have_text('0')
    expect(page.locator('#blueScore')).to_have_text('5')
    score_sheet = page.locator('#scoreSheet').inner_text()
    assert '第 1 局' in score_sheet and '海蓝队得 3 分' in score_sheet and '第 2 局' in score_sheet and '海蓝队得 2 分' in score_sheet
    with page.expect_download() as exported:
        page.locator('#exportBtn').click()
    assert json.loads(exported.value.path().read_bytes()) == fixture
    saved = raw(page, ICE_KEY)

    def play(fast):
        page.locator('#fast').set_checked(fast)
        page.locator('#replayBtn').click()
        expect(page.locator('#summary b')).to_have_text('0')
        frames = []
        for i in range(1, 13):
            next_button = page.locator('#next')
            next_button.click()
            expect(page.locator('#summary b')).to_have_text(str(i))
            # The pager advances only after the animation promise settles. Capture real canvas
            # for a settled position (not CSS layout or a transient animation frame).
            state = page.locator('#ice').evaluate('el => el.toDataURL()')
            assert len(state) > 100, 'canvas did not render a position'
            frames.append((sha256(state.encode()).hexdigest(), page.locator('#scoreSheet').inner_text()))
        expect(page.locator('#next')).to_be_disabled()
        expect(page.locator('#scoreSheet')).to_have_text(score_sheet)
        page.locator('#action').click()
        expect(page.locator('#ctlTitle')).to_have_text('比赛结束')
        assert raw(page, ICE_KEY) == saved and count(page, ICE_KEY) == 1
        return frames

    fast, normal = play(True), play(False)
    assert len({item[0] for item in fast}) >= 6, 'expected materially different settled boards'
    assert fast == normal, 'fast and normal differ at a settled board or score'
    page.reload()
    expect(page.locator('#scoreSheet')).to_have_text(score_sheet)
    assert raw(page, ICE_KEY) == saved and count(page, ICE_KEY) == 0
    return {'shots':12, 'finished_ends':[3,2], 'red_score':0, 'blue_score':5,
            'matching_canvas_and_score_pairs':len(fast), 'export_equal':True,
            'replay_writes':0, 'reload_writes':0}


def bearoff(context, url, directory, errors):
    page = watch_page(context, url, errors)
    state = lambda: parsed(page, BEAROFF_KEY)['g']
    assert state()['rolled'] == [4,1]
    first = page.locator('#board [data-from="4"]')
    first.focus()
    page.keyboard.press('Enter')
    choice = page.locator('#options').get_by_role('button', name='4 → off (4)', exact=True)
    expect(choice).to_be_focused()
    page.keyboard.press('Enter')
    assert state()['remaining'] == [1] and state()['boards'][0] == [1,2,1,1,1,2]
    assert len(state()['history']) == 3
    midturn = raw(page, BEAROFF_KEY)
    page.reload()
    assert raw(page, BEAROFF_KEY) == midturn
    # The current app performs an idempotent boot save. Assert no writes during replay,
    # not that boot had none.
    before = count(page, BEAROFF_KEY)
    page.locator('#replay').click()
    expect(page.locator('#pager')).to_have_text('1 / 3')
    page.locator('#next').focus()
    page.keyboard.press('Enter')
    expect(page.locator('#pager')).to_have_text('2 / 3')
    page.keyboard.press('Enter')
    expect(page.locator('#pager')).to_have_text('3 / 3')
    expect(page.locator('#prev')).to_be_focused()
    page.keyboard.press('Enter')
    expect(page.locator('#pager')).to_have_text('2 / 3')
    page.keyboard.press('Escape')
    expect(page.locator('#modal')).to_be_hidden()
    assert raw(page, BEAROFF_KEY) == midturn and count(page, BEAROFF_KEY) == before
    page.locator('#board [data-from="1"]').focus()
    page.keyboard.press('Enter')
    last = page.locator('#options').get_by_role('button', name='1 → off (1)', exact=True)
    expect(last).to_be_focused()
    page.keyboard.press('Enter')
    assert state()['turn'] == 1 and state()['remaining'] == []
    assert state()['boards'][0] == [0,2,1,1,1,2] and len(state()['history']) == 4
    after = raw(page, BEAROFF_KEY)
    page.reload()
    assert raw(page, BEAROFF_KEY) == after and state()['turn'] == 1
    return {'opening_dice':[4,1], 'half_turn_remaining':[1], 'replay_checked_frames':3,
            'replay_writes':0, 'reload_bytes_equal':True, 'returned_turn':'Red'}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('checkout', type=Path)
    ap.add_argument('--case', choices=(*PROJECTS, 'all'), default='all')
    ap.add_argument('--chromium', default=os.getenv('CHROMIUM') or os.getenv('CHROMIUM_PATH'))
    args = ap.parse_args()
    functions = {'salt-cairn':salt_cairn, 'button-ice':button_ice, 'bearoff':bearoff}
    root = args.checkout.resolve()
    todo = tuple(PROJECTS) if args.case == 'all' else (args.case,)
    for k in todo:
        assert (root / PROJECTS[k] / 'index.html').is_file(), f'missing {PROJECTS[k]}/index.html'
    class Quiet(SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass
    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=root))
    Thread(target=server.serve_forever, daemon=True).start()
    base = f'http://127.0.0.1:{server.server_port}/'
    report = {}
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=args.chromium, args=['--no-sandbox'])
            print('Chromium', browser.version, flush=True)
            for key in todo:
                # Keep actual motion enabled for the fast vs normal Button Ice test.
                context = browser.new_context(viewport={'width':1280,'height':900},
                    device_scale_factor=1, reduced_motion='no-preference' if key == 'button-ice' else 'reduce')
                context.add_init_script(WRITE_COUNTER)
                errors = []
                report[key] = functions[key](context, base + PROJECTS[key] + '/index.html', root / PROJECTS[key], errors)
                assert not errors, (key, errors)
                context.close()
                print(json.dumps({key:report[key]}, ensure_ascii=False), flush=True)
            browser.close()
    finally:
        server.shutdown()
        server.server_close()


if __name__ == '__main__':
    main()
