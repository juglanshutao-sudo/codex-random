"""Exercise real Chromium over HTTP. Override EVIDENCE to keep alternate captures."""
import functools, os
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread
from pathlib import Path
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[1]
out=Path(os.environ.get('EVIDENCE',root/'evidence'));out.mkdir(exist_ok=True,parents=True)
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
s=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=root))
Thread(target=s.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{s.server_port}/'
def solve(page):
    steps=0
    while page.locator('#hint').is_visible():
        page.locator('#hint').click()
        hint=page.locator('.hinted')
        assert hint.count()==1 and hint.evaluate('e=>e===document.activeElement')
        page.keyboard.press('Enter');steps+=1
        assert steps<=25
    assert 'Chart complete' in page.locator('#advice').inner_text()
    return steps
def rehearse(page,n,outpath=None):
    page.locator('#hint').click()
    snapshot=page.evaluate("localStorage.getItem('nightcharts-lantern-parity-v1')")
    before=page.locator('.cell').evaluate_all("nodes=>nodes.map(n=>n.getAttribute('aria-pressed')==='true')")
    goal=page.locator('#target span').evaluate_all("nodes=>nodes.map(n=>n.classList.contains('lit'))")
    page.locator('#rehearse').click()
    dialog=page.get_by_role('dialog',name='Route rehearsal')
    def frame():
        return dialog.locator('#trial-grid button').evaluate_all("ns=>ns.map(n=>n.classList.contains('lit'))")
    assert frame()==before
    route=[]
    while dialog.locator('#forward-step').is_enabled():
        old=frame()
        dialog.locator('#forward-step').click()
        name=dialog.locator('#frame-title').inner_text().split()[-1]
        x=ord(name[0])-ord('A');y=int(name[1:])-1;route.append((x,y))
        new=frame()
        assert all((old[i]!=new[i])==(abs(i%n-x)+abs(i//n-y)<=1) for i in range(n*n))
        if outpath and len(route)==2:
            dialog.locator('#trial-grid button').nth(n+1).click()
            page.screenshot(path=outpath,full_page=True)
    assert frame()==goal
    for i in range(n*n):
        dialog.locator('#trial-grid button').nth(i).click()
        count=sum(abs(i%n-x)+abs(i//n-y)<=1 for x,y in route)
        text=dialog.locator('#parity').inner_text()
        assert ('odd count' if count%2 else 'even count' if count else 'No switch') in text
        assert (before[i]^(count%2))==goal[i]
    for _ in route:dialog.locator('#back-step').click()
    assert frame()==before and dialog.locator('#back-step').is_disabled()
    dialog.locator('#exit-trial').click()
    assert page.evaluate("localStorage.getItem('nightcharts-lantern-parity-v1')")==snapshot
    print(f'{n}×{n} rehearsal: all {len(route)} forward/back frames and {n*n} local parity traces match independent checks; save unchanged.')
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=os.getenv('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox'])
    c=b.new_context(viewport={'width':1280,'height':820});page=c.new_page();errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)));page.goto(url,wait_until='networkidle')
    page.screenshot(path=out/'desktop.png',full_page=True)
    page.locator('.cell').first.focus();page.keyboard.press('ArrowRight')
    assert page.evaluate('document.activeElement.dataset.cell')=='1'
    page.keyboard.press('Space');assert page.locator('#moves').inner_text()=='1'
    on=page.locator('.cell.on').count();page.close();page=c.new_page();page.goto(url)
    assert page.locator('#moves').inner_text()=='1' and page.locator('.cell.on').count()==on
    page.locator('#reset').click();page.keyboard.press('Escape');assert page.locator('#moves').inner_text()=='1'
    page.locator('#reset').click();page.locator('#confirm-reset').click()
    for k,n in enumerate([2,4,8]):
        if k<2:rehearse(page,k+3,out/'rehearsal.png' if k==1 else None)
        assert solve(page)==n
        print('chapter',k+1,'solved in',n,'keyboard hint moves')
        if k<2:page.locator('#next').click()
    page.screenshot(path=out/'solved.png',full_page=True)
    page.locator('#next').click();page.locator('#seed').fill('731');page.get_by_text('Play seeded chart').click()
    before=page.locator('#grid').inner_html();page.locator('.cell').first.click()
    page.locator('#reset').click();page.locator('#confirm-reset').click()
    assert page.locator('#grid').inner_html()==before
    assert solve(page)>0;print('seed 731 reset reproduced exact initial chart; solved.')
    m=b.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,reduced_motion='reduce')
    mob=m.new_page();mob.on('pageerror',lambda e:errors.append(str(e)));mob.goto(url,wait_until='networkidle')
    mob.locator('#hint').tap();mob.screenshot(path=out/'mobile.png',full_page=True);mob.locator('.hinted').tap()
    assert mob.locator('#moves').inner_text()=='1' and mob.evaluate('innerWidth===390 && document.documentElement.scrollWidth===390')
    mob.locator('#hint').tap();mob.locator('#rehearse').tap()
    mob.locator('#forward-step').tap()
    assert mob.locator('#trial-grid .lit').count()==5
    assert mob.evaluate('document.documentElement.scrollWidth===390')
    mob.locator('#exit-trial').tap()
    repaired=b.new_page();repaired.goto(url)
    repaired.evaluate('''() => {
        const empty={pattern:0,moves:0,best:null,hints:0};
        const v={version:1,id:0,seed:1847,runs:[{...empty,pattern:129,moves:2},empty,empty,empty]};
        localStorage.setItem('nightcharts-lantern-parity-v1',JSON.stringify(v));
    }''');repaired.reload()
    assert 'Best on this chart: 2.' in repaired.locator('#advice').inner_text()
    assert 'above, below, left or right' in repaired.locator('.intro p').inner_text()
    print('Reopened V1 reviewer counterexample: solved in 2 / best 2. Rule specifies orthogonal neighbors.')
    denied=b.new_context()
    denied.add_init_script("Storage.prototype.setItem=function(){throw new DOMException('quota','QuotaExceededError')}")
    d=denied.new_page();d.goto(url);d.locator('.cell').first.click();d.locator('.cell').first.click()
    assert d.locator('#moves').inner_text()=='2' and 'unavailable' in d.locator('#save-status').inner_text()
    print('Storage write failure retains both in-memory moves.')
    assert not errors,errors
    print('390px touch + 1280px keyboard + reopen + chart progression + seed replay passed. Chromium',b.version)
    b.close()
s.shutdown()
