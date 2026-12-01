import json, pathlib, sys
from playwright.sync_api import sync_playwright
root=pathlib.Path('/workspace/lab-1cb6/tack-signals--1cb6--p10')
import http.server, threading
from functools import partial
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),partial(http.server.SimpleHTTPRequestHandler,directory=root))
threading.Thread(target=server.serve_forever,daemon=True).start()
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':390,'height':844},accept_downloads=True)
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto(f'http://127.0.0.1:{server.server_port}/index.html')
    assert page.evaluate('document.documentElement.scrollWidth===innerWidth')
    page.locator('[data-pick=N]').click()
    page.reload()
    assert page.locator('.slot.filled').count()==1
    page.locator('[data-pick=S]').click()
    page.locator('[data-remove="1"]').click()
    page.locator('[data-pick=E]').click()
    page.locator('#commit').click()
    assert '2 BEATS' in page.locator('#footerStatus').inner_text()
    for pair in ['SS','ES','NE','NH','EH']:
        for k in pair: page.locator('[data-pick='+k+']').click()
        page.locator('#commit').click()
    assert 'wins' in page.locator('#signalHeading').inner_text()
    assert '11' in page.locator('#currentGoal').inner_text()
    page.locator('#commit').click()
    page.locator('#prev').click()
    assert '10 / 11' in page.locator('#dialogBody').inner_text()
    page.keyboard.press('Escape')
    page.locator('#courseOpen').click()
    with page.expect_download() as download: page.locator('#export').click()
    data=pathlib.Path(download.value.path()).read_bytes()
    page.locator('#seed').fill('713')
    page.locator('#sail').click()
    page.locator('#courseOpen').click()
    for payload in [b'{"version":1}', b'['+b' '*33000+b']']:
        page.locator('#file').set_input_files(dict(name='bad.json',mimeType='application/json',buffer=payload))
        page.get_by_text('Invalid race sheet.',exact=False).wait_for()
    page.locator('#file').set_input_files(dict(name='saved.json',mimeType='application/json',buffer=data))
    page.locator('dialog').wait_for(state='hidden')
    page.reload()
    assert 'wins' in page.locator('#signalHeading').inner_text()
    print(json.dumps(dict(browser=browser.version,victor=page.locator('#signalHeading').inner_text(),
        status=page.locator('#footerStatus').inner_text(),snapshot=json.loads(data),errors=errors,
        visible_weather=page.locator('#weather').is_visible(),visible_flags=page.locator('[data-pick=N]').is_visible(),
        bottom_hint=page.locator('#safe').inner_text()),ensure_ascii=False))
    page.locator('#rematch').click()
    assert 'beat 0' in page.locator('#wakeCompare').inner_text()
    for order in ('N','E'):
        page.locator('[data-pick='+order+']').click()
    page.locator('#commit').click()
    assert 'level on eastward progress' in page.locator('#wakeCompare').inner_text()
    assert 'beat 2' in page.locator('#wakeCompare').inner_text()
    ring = page.locator('#chart ellipse[stroke="#86580a"]')
    assert ring.count()==1
    page.locator('#wakeToggle').uncheck()
    assert ring.count()==0
    page.reload()
    assert not page.locator('#wakeToggle').is_checked() and ring.count()==0
    page.locator('#wakeToggle').check()
    assert ring.count()==1
    for order in ('H','H'): page.locator('[data-pick='+order+']').click()
    page.locator('#commit').click()
    assert 'behind' in page.locator('#wakeCompare').inner_text()
    print('WAKE:',page.locator('#wakeCompare').inner_text(), 'errors',errors)
    assert not errors
