"""Real Chromium smoke run. python -m pip install playwright; chromium on PATH."""
from pathlib import Path
import shutil
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread
from playwright.sync_api import sync_playwright
here=Path(__file__).resolve().parent
plans=[['UU','RRRRR'],['UU','RRRRRUU','RRRRRRRRR'],['UULL','DDLL','RRRRRRRR'],['UU','DDLL','RRRRRRRUU','RRRRRUDDRRRR']]
keys=dict(U='ArrowUp',D='ArrowDown',L='ArrowLeft',R='ArrowRight',W='Space')
server=ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=here))
Thread(target=server.serve_forever,daemon=True).start()
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
    for mobile in (False,True):
        page=b.new_page(viewport=dict(width=390 if mobile else 1280,height=844 if mobile else 900),has_touch=mobile)
        errors=[]
        page.on('pageerror',lambda exc:errors.append(str(exc)))
        page.goto(f'http://127.0.0.1:{server.server_port}/index.html')
        for i,plan in enumerate(plans):
            for j,tape in enumerate(plan):
                for a in tape:
                    if mobile:page.locator('[data-act='+a+']').tap()
                    else:page.keyboard.press(keys[a])
                if j+1<len(plan):page.locator('#record').click()
                if i==0 and j==0:
                    page.reload()
                    assert 'ECHO 1' in page.locator('#tapes').inner_text()
                if i==0 and j==1:
                    page.locator('#scrub').fill('3')
                    assert page.locator('#turn').inner_text()=='3 / 5'
                    active=page.locator('#tapes [aria-current="step"]').all_text_contents()
                    assert active==['3','=','→'],active
                    assert page.locator('#switchstate').inner_text()=='Echo 1 on A · open: A'
                    if mobile:
                        gap=page.locator('.pad').bounding_box()['y']-page.locator('#map').bounding_box()['y']-page.locator('#map').bounding_box()['height']
                        assert 0 <= gap < 45,gap
                    page.screenshot(path=here/'evidence'/('mobile-v3.png' if mobile else 'desktop-v3.png'),full_page=True)
                    page.locator('#resume').click()
                    assert page.locator('#turn').inner_text()=='5 / 5'
            assert 'steps' in page.locator('#note').inner_text()
            if i!=3:page.locator('#next').click()
        assert 'All four letters' in page.locator('#note').inner_text()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        assert not errors,errors
        print('touch' if mobile else 'keyboard',page.locator('#note').inner_text(),page.locator('#map').bounding_box())
        page.close()
    page=b.new_page(viewport=dict(width=320,height=640))
    page.goto(f'http://127.0.0.1:{server.server_port}/index.html')
    page.evaluate("localStorage.setItem('echo-courier.1','{')")
    page.reload()
    assert 'could not be read' in page.locator('#storage').inner_text()
    page.keyboard.press('ArrowRight')
    assert page.locator('#storage').is_hidden()
    page.reload()
    assert page.locator('#turn').inner_text()=='1 / 1'
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    page.evaluate("() => { Storage.prototype.setItem=function(){throw new Error('quota')}; }")
    page.keyboard.press('ArrowUp')
    assert 'temporary' in page.locator('#storage').inner_text()
    page.reload()
    assert page.locator('#turn').inner_text()=='1 / 1'
    print('Corrupt archive recovered after a saved step; rejected write retained prior archive. 320px viewport fits.')
    b.close()
