"""Regression journeys for recorded input, focus, and saves made by the V1 browser."""
import argparse
import functools
import json
import shutil
import threading
import sys
sys.dont_write_bytecode = True
import spike
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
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
    fixtures = json.loads((ROOT/'evidence/revisions/v1-saves.json').read_text())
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

def challenge_journey(browser, url, device, seed, viewport):
    ctx=browser.new_context(has_touch=device=='mobile',viewport=viewport)
    p=ctx.new_page()
    def press(selector):
        b=p.locator(selector)
        b.tap() if device=='mobile' else b.click()
    p.goto(url+f'?folio={seed}')
    press('#nav-draft')
    # Express an allocation via the same swap control a player uses.
    p.locator('#ward-0').select_option('1')
    draft=(1,0,2)
    press('#audit-draft')
    clues=[]
    for li in p.locator('.log li:has(b)').all():
        wards,works=li.locator('b').inner_text().split(' · ')
        qp=spike.pairs.index(tuple(['Quay','Bank','Rise'].index(n) for n in wards.split(' & ')))
        op=spike.pairs.index(tuple(['Ferry','Lamps','Crane'].index(n) for n in works.split(' / ')))
        clues.append((qp*3+op,int(li.locator('small').inner_text()[0])))
    pool=[w for w in spike.valid if all(spike.count(w,spike.questions[q])==n for q,n in clues)]
    supports=[w for w in pool if spike.strong(w,draft)]
    counters=[w for w in pool if not spike.strong(w,draft)]
    assert 0<len(supports)<len(pool)
    assert p.locator('#case-count').inner_text().startswith(f'{len(supports)} of {len(pool)} profiles')
    chosen=min(1,len(counters)-1)
    p.locator('#counter-index').select_option(str(chosen))
    example=counters[chosen]
    read=p.locator('.witness li span').all_text_contents()
    works=['Ferry','Lamps','Crane']
    assert read==[' › '.join(works[n] for n in order) for order in example]
    p.get_by_text('Check this example against the minutes').click()
    for li,(_,n) in zip(p.locator('.receipts li').all_inner_texts(),clues,strict=True):
        assert f'Example {n}–{2-n} · recorded {n}–{2-n}' in li
    p.get_by_text('Check this example against the minutes').click()
    forecasts=[]
    q_diff=None
    for q in range(9):
        if any(i==q for i,_ in clues):continue
        p.locator('#rehearsal').select_option(str(q))
        a=spike.count(example,spike.questions[q])
        b=spike.count(supports[0],spike.questions[q])
        msg=p.locator('#rehearsal-result').inner_text()
        assert f'Counterexample {a}–{2-a} · Supporting example {b}–{2-b}' in msg
        assert ('different votes' in msg)==(a!=b)
        forecasts.append([q,a,b])
        if a!=b and q_diff is None:q_diff=q
    assert q_diff is not None
    p.locator('#rehearsal').select_option(str(q_diff))
    p.locator('#case-title').evaluate("(el)=>el.closest('section').scrollIntoView({block:'start'})")
    assert p.evaluate('document.documentElement.scrollWidth <= document.documentElement.clientWidth')
    p.screenshot(path=str(args.output/f'{device}-counterexample.png'))
    if device=='mobile':
        p.locator('.rehearse').evaluate("(el)=>el.scrollIntoView({block:'start'})")
        p.screenshot(path=str(args.output/'mobile-comparison.png'))
    before=p.locator('.budget').inner_text()
    press('#prepare-motion')
    assert p.locator('.budget').inner_text()==before
    assert p.locator(f'#pick-0-{q_diff//3}').get_attribute('aria-pressed')=='true'
    assert p.locator(f'#pick-1-{q_diff%3}').get_attribute('aria-pressed')=='true'
    press('#ask')
    observed=int(p.locator('.tallies b').first.inner_text())
    press('#nav-evidence');press('#audit-open')
    reduced=[w for w in pool if spike.count(w,spike.questions[q_diff])==observed]
    assert p.locator('#case-count').inner_text().startswith(f'{sum(spike.strong(w,draft) for w in reduced)} of {len(reduced)} profiles')
    # Read a record that admits a proof from its opening minutes, and an impossible draft.
    p.goto(url+'?folio=4294967295')
    press('#nav-evidence');press('#audit-open')
    assert p.locator('#case-count').inner_text().startswith('0 of 5 profiles')
    assert p.locator('#rehearsal').count()==0
    press('#nav-draft')
    for ward,work in enumerate((2,0,1)):
        p.locator(f'#ward-{ward}').select_option(str(work))
    press('#audit-draft')
    assert p.locator('#case-count').inner_text().startswith('5 of 5 profiles')
    assert p.locator('#case-proof').is_visible() and p.locator('.witness').count()==0
    ctx.close()
    return dict(device=device,seed=seed,clues=clues,allocation=draft,compatible=len(pool),support=len(supports),
                witness_rankings=read,forecasts=forecasts,paid_question=q_diff,observed=observed,
                posterior=len(reduced),support_after=sum(spike.strong(w,draft) for w in reduced),
                zero_support_verified=True,proven_verified=True)

with ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(ROOT))) as server, sync_playwright() as pw:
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
        report['counterexample_journeys']=[
            challenge_journey(browser,url,'desktop',3179,dict(width=1440,height=960)),
            challenge_journey(browser,url,'mobile',16073,dict(width=360,height=640))]
    name='v1-reproduction.json' if args.baseline else 'input-regressions.json'
    (args.output/name).write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report))
    browser.close()
    server.shutdown()
