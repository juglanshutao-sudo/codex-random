from functools import partial
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from pathlib import Path
from threading import Thread
import sys,json,io,wave
import numpy as np
from playwright.sync_api import sync_playwright
out=Path(__file__).resolve().parent
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=sys.argv[1]))
Thread(target=server.serve_forever,daemon=True).start()
def emit(**values):print(json.dumps(values,ensure_ascii=False),flush=True)
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1024,'height':768})
    errs=[];page.on('pageerror',lambda e:errs.append(str(e)))
    page.goto(f'http://127.0.0.1:{server.server_port}/')
    act=lambda a:page.locator('[data-a="'+a+'"]:visible').first.click()
    act('settings');page.select_option('#k','4');page.select_option('#cut','11');act('apply')
    for i in range(7):act('give')
    act('startmix')
    moves='RLLLRRRLRRLRRLLR'
    assert moves.count('L')==7 and len(moves)==16
    for s in moves:act(s)
    assert page.locator('.mini').count()==0;act('repeat')
    assert '预言之外' in page.locator('#desk h2').inner_text()
    deck=list(range(1,17));deck=deck[11:]+deck[:11]
    parts={'L':list(reversed(deck[:7])),'R':deck[7:]};after=[parts[s].pop(0) for s in moves]
    seen=lambda:[int(x) for x in page.locator('.mini small').evaluate_all("es=>es.map(e=>e.textContent.slice(1))")]
    assert seen()==after
    emit(moves=moves,identities=after,k=4,cut=11,dealt=7,prediction=page.locator('#desk h2').inner_text(),groups=page.locator('.cluster small').all_text_contents())
    page.set_viewport_size({'width':320,'height':568});page.screenshot(path=out/'mobile-reveal.png',full_page=True)
    emit(mobileWidth=page.evaluate('document.documentElement.scrollWidth'))
    page.set_viewport_size({'width':1024,'height':768})
    scrub=page.locator('#scrub');scrub.scroll_into_view_if_needed();bb=scrub.bounding_box()
    y=bb['y']+bb['height']/2;right=bb['x']+bb['width']-8;left=bb['x']+8
    page.mouse.move(right,y);page.mouse.down();page.mouse.move(left,y,steps=40);page.mouse.up()
    emit(dragFrom=16,dragTo=0,rangeAfterDrag=scrub.input_value(),afterDragCount=len(seen()))
    page.screenshot(path=out/'drag-result.png',full_page=True)
    scrub.focus();page.keyboard.press('Home');assert len(seen())==0
    for i in range(7):page.keyboard.press('ArrowRight')
    assert seen()==after[:7];act('full');act('rule-lift')
    emit(counter=page.locator('#table .tablefoot').inner_text(),groups=page.locator('.cluster small').all_text_contents())
    act('rule-deal')
    with page.expect_download() as dl:act('download')
    data=dl.value.path().read_bytes()
    assert json.loads(data)['moves']==moves
    act('again');page.locator('#file').set_input_files({'name':'custom.json','mimeType':'application/json','buffer':data})
    page.wait_for_selector('.mini');assert seen()==after
    emit(roundtrip=True,errors=errs)
    browser.close()
server.shutdown()
