"""Regression journeys for recorded input, focus, and saves made by the V1 browser."""
import argparse
import functools
import json
import shutil
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright

HOME = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument('--baseline', action='store_true', help='Capture pre-fix behavior on an actual V1 checkout')
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args()
args.output.mkdir(parents=True, exist_ok=True)
KEY = 'proof-of-weights.campaign.v1'
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

def saved(p):
    return json.loads(p.evaluate('(key) => localStorage.getItem(key)', KEY))

def regression(p, url):
    p.goto(url)
    before = p.locator('.budget').inner_text()
    p.locator('#ask').dblclick()
    after = p.locator('.budget').inner_text()
    p.locator('#nav-evidence').click()
    log = p.locator('.log li b').all_text_contents()
    p.goto(url + '?folio=16073')
    p.locator('#nav-evidence').click()
    p.get_by_text('Inspect complete profiles', exact=False).click()
    p.locator('#next-page').focus()
    pages = []
    for _ in range(8):
        p.keyboard.press('Enter')
        pages.append([p.locator('.pager span').text_content(), p.evaluate('document.activeElement.id')])
    reverse = []
    p.locator('#prev-page').focus()
    for _ in range(8):
        p.keyboard.press('Enter')
        reverse.append([p.locator('.pager span').text_content(), p.evaluate('document.activeElement.id')])
    return dict(before=before, after=after, log=log, forward=pages, backward=reverse)

def v1_fixtures(p, url):
    p.goto(url+'?folio=49001')
    p.locator('#ask').click()
    p.locator('#nav-draft').click()
    p.locator('#ward-0').select_option('2')
    fixtures = {'draft': saved(p)}
    for hearing in range(3):
        p.locator('#nav-draft').click()
        p.locator('#file').click()
        p.locator('#confirm-file').click()
        if hearing == 1:
            fixtures['verdict'] = saved(p)
        p.locator('#next').click()
    fixtures['archive'] = saved(p)
    return fixtures

def resume(browser, url):
    fixtures = json.loads((HOME/'evidence/revisions/v1-saves.json').read_text())
    for name, fixture in fixtures.items():
        p = browser.new_page()
        p.goto(url)
        p.evaluate('([key, state]) => localStorage.setItem(key, JSON.stringify(state))', [KEY,fixture])
        p.reload()
        assert saved(p) == fixture
        if name == 'draft':
            assert p.locator('#ward-0').input_value() == '2'
            p.locator('#file').click()
            p.locator('#confirm-file').click()
            assert p.locator('.verdict').is_visible()
        elif name == 'verdict':
            p.locator('#next').click()
            assert saved(p)['act'] == 2
        else:
            with p.expect_download():
                p.locator('#download').click()
            p.locator('#replay').click()
            assert saved(p)['seed'] == fixture['seed'] and saved(p)['history'] == []
        p.close()
    return list(fixtures)

with ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(HOME))) as server, sync_playwright() as pw:
    threading.Thread(target=server.serve_forever,daemon=True).start()
    url=f'http://127.0.0.1:{server.server_port}/'
    browser=pw.chromium.launch(executable_path=shutil.which('chromium'), args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':960})
    report=regression(page,url)
    if args.baseline:
        assert report['after'].startswith('4') and report['forward'][1][0]=='Page 1 of 9'
        fixtures=v1_fixtures(page,url)
        (args.output/'v1-saves.json').write_text(json.dumps(fixtures,indent=2)+'\n')
    else:
        assert report['before'].startswith('6') and report['after'].startswith('5') and len(report['log'])==3
        assert report['forward']==[[f'Page {i} of 9','next-page' if i<9 else 'prev-page'] for i in range(2,10)]
        assert report['backward']==[[f'Page {i} of 9','prev-page' if i>1 else 'next-page'] for i in range(8,0,-1)]
        report['old_saves_resumed']=resume(browser,url)
    name='v1-reproduction.json' if args.baseline else 'input-regressions.json'
    (args.output/name).write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report))
    browser.close()
    server.shutdown()
