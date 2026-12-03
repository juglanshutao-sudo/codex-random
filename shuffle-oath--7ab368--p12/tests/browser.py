"""Run a real desktop and mobile session. Optional --capture writes screenshots."""
from contextlib import contextmanager
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from threading import Thread
import json
import sys
import shutil
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
@contextmanager
def hosting():
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(ROOT)))
    thread=Thread(target=server.serve_forever,daemon=True)
    thread.start()
    try: yield f'http://127.0.0.1:{server.server_port}/'
    finally:
        server.shutdown()
        server.server_close()

def run(browser,url,name,width,height):
    page=browser.new_page(viewport={'width':width,'height':height},device_scale_factor=1)
    errors=[]
    page.on('pageerror',lambda exc:errors.append(str(exc)))
    page.goto(url)
    def act(a): page.locator('[data-a="'+a+'"]:visible').first.click()
    def shot(label):
        if '--capture' in sys.argv:
            page.screenshot(path=str(ROOT/'evidence'/f'{name}-{label}.png'),full_page=True)
    act('settings')
    page.locator('#cut').select_option('2')
    act('apply')
    for _ in range(5): act('give')
    act('startmix')
    for ch in 'RLL':act(ch)
    assert '已入列 3 / 12' in page.locator('#table').inner_text()
    shot('interleave')
    act('undo')
    for ch in 'LRRLRRLLRR':act(ch)
    assert page.locator('#desk h2').inner_text()=='签下预测'
    assert page.locator('.mini').count()==0
    act('all')
    assert page.locator('#desk h2').inner_text()=='预测命中'
    assert page.locator('.cluster:not(.bad)').count()==4
    assert page.locator('.mini').count()==12
    shot('reveal')
    with page.expect_download() as d:act('download')
    raw=Path(d.value.path()).read_bytes()
    assert json.loads(raw)==json.loads((ROOT/'examples'/'salon.json').read_text())
    act('again')
    page.locator('#file').set_input_files({'name':'again.json','mimeType':'application/json','buffer':raw})
    page.wait_for_selector('.cluster')
    assert '#08' in page.locator('.mini').first.inner_text()
    slider=page.locator('#scrub')
    slider.scroll_into_view_if_needed()
    box=slider.bounding_box()
    y=box['y']+box['height']/2
    page.mouse.move(box['x']+box['width']-8,y)
    page.mouse.down()
    page.mouse.move(box['x']+3,y,steps=36)
    page.mouse.up()
    assert slider.input_value()=='0'
    assert page.locator('.mini').count()==0
    slider.press('ArrowRight')
    assert slider.input_value()=='1'
    slider.fill('3')
    assert page.locator('.mini').count()==3
    bad=json.loads(raw);bad['moves']='L'*12
    page.locator('#file').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':json.dumps(bad).encode()})
    page.wait_for_function("document.querySelector('#notice').textContent.includes('空叠')")
    assert page.locator('.mini').count()==3
    act('rule-lift')
    act('find')
    assert '共 792 条洗序' in page.locator('#certificate').inner_text()
    act('load-witness')
    assert page.locator('.cluster.bad').count()>0
    if '--capture' in sys.argv: page.screenshot(path=str(ROOT/'evidence'/f'{name}-v3-witness.png'),full_page=True)
    act('origin')
    assert page.locator('.cluster:not(.bad)').count()==4
    act('example')
    assert page.locator('.cluster.bad').count()>0
    page.reload()
    page.locator('#help').click()
    act('last')
    assert page.locator('.cluster:not(.bad)').count()==4
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    assert not errors,errors
    page.close()
    return {'viewport':[width,height],'mix':'RLLRRLRRLLRR','hiddenUntilPrediction':True,'continuousDragToZero':True,'exportImportExact':True,'invalidPreservedActiveReplay':True,'counterexampleSeen':True,'restoredLastCompleted':True,'uncaughtErrors':errors}

with hosting() as url,sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
    print(json.dumps({x:run(browser,url,x,w,h) for x,w,h in [('desktop',1280,850),('mobile',390,844)]},ensure_ascii=False,indent=2))
    browser.close()
