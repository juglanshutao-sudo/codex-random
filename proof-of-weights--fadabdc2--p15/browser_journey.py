"""Play both viewport campaigns using only rendered public clues and native controls."""
import argparse
import functools
import http.server
import threading
import json
import shutil
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

sys.dont_write_bytecode = True
import spike

ROOT=Path(__file__).resolve().parent
parser=argparse.ArgumentParser()
parser.add_argument('--output',type=Path,default=ROOT/'evidence')
out=parser.parse_args().output
out.mkdir(parents=True,exist_ok=True)
class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(QuietHandler,directory=str(ROOT)))
threading.Thread(target=server.serve_forever,daemon=True).start()
origin=f'http://127.0.0.1:{server.server_port}/'
wards=['Quay','Bank','Rise']
def no_overflow(page):
    assert page.evaluate('document.documentElement.scrollWidth <= document.documentElement.clientWidth')
def minutes(page,works):
    page.locator('#nav-evidence').click()
    clues=[]
    for item in page.locator('.log li:has(b)').all():
        label=item.locator('b').inner_text()
        ward,work=label.split(' · ')
        pair=lambda names,vals:spike.pairs.index(tuple(names.index(v) for v in vals))
        q=3*pair(wards,ward.split(' & '))+pair(works,work.split(' / '))
        count=int(item.locator('small').inner_text()[0])
        clues.append((q,count))
    return clues
def campaign(browser,device,folio,viewport):
    ctx=browser.new_context(viewport=viewport,has_touch=device=='mobile',
                            reduced_motion='reduce',device_scale_factor=1,accept_downloads=True)
    page=ctx.new_page()
    errors=[]
    page.on('pageerror',lambda exc:errors.append(str(exc)))
    page.goto(origin+'?folio='+str(folio))
    page.locator('canvas').wait_for()
    no_overflow(page)
    page.screenshot(path=str(out/(device+'-hearing.png')))
    if device=='mobile':
        page.locator('#ask').scroll_into_view_if_needed()
        page.screenshot(path=str(out/'mobile-floor.png'))
        page.evaluate('window.scrollTo(0,0)')
    page.locator('#show-rules').focus()
    page.keyboard.press('Enter')
    assert page.locator('dialog').is_visible()
    page.keyboard.press('Escape')
    assert not page.locator('dialog').is_visible()
    history=[]
    first_minutes=None
    for act,works in enumerate([['Ferry','Lamps','Crane'],['Pump','Sluice','Cistern'],['Kitchen','Clinic','School']]):
        clues=minutes(page,works)
        if act==0: first_minutes=list(clues)
        page.locator('summary').click()
        if page.locator('#next-page').is_enabled():
            page.locator('#next-page').click()
            assert 'Page 2' in page.locator('.pager').inner_text()
        page.locator('#nav-hearing').click()
        steps=[]
        while True:
            pool=tuple(i for i,a in enumerate(spike.answers) if all(a[q]==n for q,n in clues))
            depth,q,kind=spike.strategy(pool)
            if kind=='file':
                assignment=spike.orders[q]
                break
            page.locator(f'#pick-0-{q//3}').click()
            page.locator(f'#pick-1-{q%3}').click()
            page.locator('#ask').click()
            count=int(page.locator('.tallies b').first.inner_text())
            assert len(pool)>0
            steps.append({'pair':q,'left':count,'candidate_count_before':len(pool)})
            clues.append((q,count))
            if len(steps)==1 and act==0:
                tally=page.locator('.tallies').inner_text()
                budget=page.locator('.budget').inner_text()
                page.reload()
                assert page.locator('.tallies').inner_text()==tally
                assert page.locator('.budget').inner_text()==budget
        page.locator('#nav-draft').click()
        for ward,work in enumerate(assignment):
            page.locator(f'#ward-{ward}').select_option(str(work))
        assert [int(x.input_value()) for x in page.locator('.assignment select').all()]==list(assignment)
        page.locator('#audit-draft').click()
        assert 'minutes prove your draft' in page.locator('#case-proof').inner_text()
        assert page.locator('#case-count').inner_text().startswith(f'{len(pool)} of {len(pool)} profiles')
        assert page.locator('#counter-index').count() == 0
        if act==0:
            page.screenshot(path=str(out/(device+'-proof.png')))
        page.locator('#nav-draft').click()
        page.locator('#file').click()
        page.locator('#revise').click()
        assert page.locator('#file').is_visible()
        page.locator('#file').click()
        page.locator('#confirm-file').click()
        assert page.locator('.verdict h2').inner_text()=='Strong charter'
        proof=page.locator('.proof').inner_text()
        assert 'proven before filing' in proof
        no_overflow(page)
        if act==0:
            page.screenshot(path=str(out/(device+'-verdict.png')),full_page=True)
            page.reload()
            assert page.locator('.proof').inner_text()==proof
        history.append(dict(hearing=act+1,public_clues=clues,motions=steps,
                            assignment=list(assignment), proof=proof))
        page.locator('#next').click()
    assert page.locator('.archive h1').inner_text()=='A town in agreement'
    page.locator('.archive-list summary').first.click()
    assert 'received' in page.locator('.archive-list details[open]').inner_text()
    page.reload()
    assert page.locator('.archive h1').inner_text()=='A town in agreement'
    page.screenshot(path=str(out/(device+'-archive.png')))
    with page.expect_download() as queued:
        page.locator('#download').click()
    download=queued.value
    download.save_as(str(out/(device+'-minutes.json')))
    exported=json.loads((out/(device+'-minutes.json')).read_text())
    assert exported['folio']==folio and len(exported['hearings'])==3
    for h,actual in zip(exported['hearings'],history):
        assert len(h['minutes'])==len(actual['public_clues']) and h['charter']==actual['assignment']
    page.locator('#replay').click()
    assert minutes(page,['Ferry','Lamps','Crane'])==first_minutes
    # Deliberately file immediately on the replay, confirming a different outcome path.
    replay=[]
    for act in range(3):
        page.locator('#nav-draft').click()
        page.locator('#file').click()
        page.locator('#confirm-file').click()
        replay.append(page.locator('.verdict h2').inner_text())
        page.locator('#next').click()
    alternate=page.locator('.archive h1').inner_text()
    assert alternate!='A town in agreement'
    page.locator('#new').click()
    assert 'Folio '+str(folio)+' ·' not in page.locator('#seed').inner_text()
    assert page.locator('#nav-hearing').is_visible()
    assert not errors, errors
    ctx.close()
    return dict(device=device,viewport=viewport,folio=folio,hearings=history,
                immediate_replay=replay,replay_ending=alternate,page_errors=errors)
with sync_playwright() as pw:
    chromium=shutil.which('chromium') or shutil.which('chromium-browser')
    browser=pw.chromium.launch(executable_path=chromium,args=['--no-sandbox'])
    result=[campaign(browser,'desktop',3179,{'width':1440,'height':960}),
            campaign(browser,'mobile',16073,{'width':360,'height':640})]
    for width in [320,720,800,1024]:
        page=browser.new_page(viewport={'width':width,'height':750})
        page.goto(origin)
        for target in ['#nav-hearing','#nav-evidence','#nav-draft']:
            page.locator(target).click();no_overflow(page)
        page.close()
    print(json.dumps({'browser':browser.version,'journeys':result},indent=2))
    browser.close()
server.shutdown()
server.server_close()
