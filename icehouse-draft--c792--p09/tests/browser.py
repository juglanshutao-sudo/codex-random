"""Optional browser verification. From project root: python3 tests/browser.py."""
import json
import os
import shutil
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
E=ROOT/'evidence'
STAGE=os.environ.get('ICEHOUSE_STAGE','v3')
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args): pass
def snapshot(p,name):
    p.screenshot(path=E/name, full_page=True, animations='disabled')
def open_page(browser,width,height):
    page=browser.new_page(viewport={'width':width,'height':height},device_scale_factor=1,has_touch=width<500)
    page.goto(URL)
    page.wait_for_function("document.querySelectorAll('.tile canvas').length===25")
    return page
def choose(p):
    # Read the visible board and rank neighboring pairs by points and cargo demand.
    tiles=p.locator('#grid button').evaluate_all("(bs)=>bs.map(b=>[b.disabled,b.getAttribute('aria-label')])")
    needed={}
    for label in p.locator('#order .need').all_text_contents():
        name,frac=label[1:].split()
        have,want=map(int,frac.split('/'))
        needed[name]=want-have
    out=[]
    for i,(off,_) in enumerate(tiles):
        if off:continue
        for j in [i+1,i+5]:
            if j>=25 or j==i+1 and i//5!=j//5 or tiles[j][0]:continue
            vals,types=[],[]
            for k in [i,j]:
                info=tiles[k][1].split()
                vals.append(int(info[2]));types.append(info[1][:-1])
            benefit=sum(min(types.count(t),n) for t,n in needed.items())
            out.append((sum(vals)+1.9*benefit,i,j))
    return max(out)[1:] if out else None
def play(p):
    moves=[]
    inspected=False
    while (pair:=choose(p)):
        if p.locator('#analysis-bar').is_visible() and not inspected:
            p.locator('#analyze').click()
            assert p.locator('#line-pick option').count()>1
            assert 'POSITIONS CHECKED' in p.locator('#analysis-meta').inner_text()
            snapshot(p,f'endgame-{STAGE}.png')
            p.locator('#line-pick').select_option(index=1)
            assert p.locator('#variation li').count()>=1
            p.get_by_role('button',name='Mark this pair').click()
            assert p.locator('.tile.choice').count()==2
            # Deselect both forecast blocks before continuing the test strategy.
            for chosen in p.locator('.tile.choice').evaluate_all("(bs)=>bs.map(b=>b.id)"):
                p.locator('#'+chosen).click()
            inspected=True
        for i in pair:p.locator('#block-'+str(i)).click()
        assert 'warmed' in p.locator('#hint').inner_text()
        p.get_by_role('button',name='Draft pair').click()
        moves.append(pair)
        if len(moves)==1:
            before=p.locator('#scores').inner_text()
            p.reload()
            assert before==p.locator('#scores').inner_text()
    assert inspected
    return moves

with ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=ROOT)) as server, sync_playwright() as pw:
    threading.Thread(target=server.serve_forever,daemon=True).start()
    URL=f'http://127.0.0.1:{server.server_port}'
    browser=pw.chromium.launch(executable_path=shutil.which('chromium'),headless=True,args=['--no-sandbox','--disable-dev-shm-usage'])
    p=open_page(browser,1365,950)
    errors=[]
    p.on('pageerror',lambda e:errors.append(str(e)))
    snapshot(p,f'desktop-{STAGE}.png')
    m=open_page(browser,390,844)
    assert m.evaluate('document.documentElement.scrollWidth===innerWidth')
    assert '◇ Glacier 0/2' in m.locator('#mobile-order').inner_text() and '≈ Brine 0/1' in m.locator('#mobile-order').inner_text()
    snapshot(m,f'mobile-{STAGE}.png')
    m.locator('#block-0').tap()
    m.locator('#block-5').tap()
    assert m.locator('.heat').count()==3
    snapshot(m,f'mobile-forecast-{STAGE}.png')
    m.locator('#draft').click()
    assert m.locator('#scores').inner_text()!=p.locator('#scores').inner_text()
    p.get_by_role('button',name='Rulebook').click()
    assert 'zero disappears' in p.get_by_role('dialog').inner_text()
    p.get_by_role('button',name='Close dialog').click()
    p.locator('#block-0').focus()
    p.keyboard.press('ArrowRight')
    assert p.evaluate('document.activeElement.id')=='block-1'
    picks=play(p)
    assert 'NO ADJACENT' in p.locator('#action-label').inner_text()
    ending=p.locator('#hint').inner_text()
    scores=p.locator('#scores').inner_text()
    snapshot(p,f'finished-{STAGE}.png')
    p.locator('#desk').click()
    with p.expect_download() as dl:p.locator('#export').click()
    dl.value.save_as(E/'sample-match.json')
    sample=json.loads((E/'sample-match.json').read_text())
    assert sample['picks']==[list(pair) for pair in picks]
    p.locator('#seed').fill('ARCTIC-5')
    p.locator('button',has_text='Start match').click()
    assert p.locator('#foot-seed').inner_text().endswith('ARCTIC-5')
    p.locator('#desk').click()
    p.locator('#file').set_input_files({'name':'invalid.json','mimeType':'application/json','buffer':b'{}'})
    p.locator('#error').get_by_text('Could not load',exact=False).wait_for()
    p.locator('#file').set_input_files(E/'sample-match.json')
    p.locator('dialog').wait_for(state='hidden')
    assert p.locator('#scores').inner_text()==scores
    p.locator('#review').click()
    p.get_by_role('button',name='Opening').click()
    assert p.locator('#grid canvas').count()==25
    cuts=0
    while p.locator('#draft').inner_text().startswith('Next'):
        p.locator('#draft').click();cuts+=1
    assert cuts>=2*len(picks)-1 and p.locator('#scores').inner_text()==scores
    p.locator('#draft').click()
    assert p.locator('#hint').inner_text()==ending
    assert not errors, errors
    print(json.dumps({'seed':sample['seed'],'picks':picks,'cuts':cuts,'result':ending,'scoreboard':scores,'browser':browser.version,'desktop':[1365,950],'mobile':[390,844],'mobile_overflow':False,'checks':['desktop and mobile draft','melt forecast','arrow navigation','reload','terminal match','JSON download, invalid and valid import','step replay','new seed','exact endgame, alternative continuation and mark preview'],'page_errors':errors},indent=2))
    browser.close()
    server.shutdown()
