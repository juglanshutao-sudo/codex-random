"""Inspect the loop seam in Chromium, edit against it, verify both published files."""
import functools
import json
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
from clearance import Quiet, ROOT

def export(page, button):
    with page.expect_download() as event:
        page.locator('#'+button).click()
    return Path(event.value.path()).read_bytes()

def check_ghost(page, direction, index, points):
    loc=page.locator('#draw .ghost.'+direction)
    assert loc.get_attribute('data-source-frame')==str(index)
    drawn=loc.locator('polygon').evaluate_all("nodes=>nodes.map(p=>[...p.points].map(v=>[v.x,v.y]))")
    assert [[[round(x,3),round(y,3)] for x,y in shape] for shape in drawn]==points

def run():
    out=ROOT/'evidence'
    source=json.loads((ROOT/'examples/moth-chase.json').read_text())
    server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(ROOT)))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    try:
        with sync_playwright() as pw:
            b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
            url=f'http://127.0.0.1:{server.server_port}/'
            page=b.new_page(viewport={'width':1280,'height':900},reduced_motion='reduce')
            page.goto(url)
            original={k:export(page,k) for k in ['save','film','print']}
            page.locator('#ghostPrev').focus()
            page.keyboard.press('Enter')
            page.locator('#ghostNext').click()
            for direction,index in [('previous',11),('next',1)]:
                check_ghost(page,direction,index,[s['points'] for s in source['frames'][index]])
            page.locator('#opacity').focus()
            page.keyboard.press('ArrowRight')
            assert float(page.locator('#draw .ghost.previous').get_attribute('opacity'))==.65
            assert all(original[k]==export(page,k) for k in original)
            page.locator('#back').click()
            assert page.locator('#current').inner_text()=='12 / 12'
            check_ghost(page,'next',0,[s['points'] for s in source['frames'][0]])
            page.locator('#forward').click()
            assert page.locator('#current').inner_text()=='01 / 12'
            page.locator('#layers').select_option('4')
            page.locator('#draw').focus()
            page.keyboard.press('ArrowRight')
            edited=json.loads(export(page,'save'))
            source['frames'][0][4]['points'][0][0]+=1
            assert edited==source
            page.locator('#mirrorTab').click()
            page.evaluate('document.fonts.ready')
            page.screenshot(path=str(out/'v3-onion-desktop.png'))
            assert page.locator('#plateView .ghost').count()==0
            page.locator('#dup').click()
            check_ghost(page,'previous',0,[s['points'] for s in edited['frames'][0]])
            page.locator('#remove').click()
            assert page.locator('#current').inner_text()=='02 / 12'
            print('Desktop: first/last wrap, exact before/after vertex geometry, slider keyboard input, export equality for JSON/print/film, one-vertex edit and insert/delete neighbours verified.')
            mobile=b.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True)
            m=mobile.new_page()
            m.goto(url)
            m.locator('#ghostPrev').tap()
            m.locator('#ghostNext').tap()
            m.locator('#back').tap()
            assert m.locator('#current').inner_text()=='12 / 12'
            m.locator('#forward').tap()
            m.evaluate('document.fonts.ready')
            m.screenshot(path=str(out/'v3-onion-mobile.png'))
            m.set_viewport_size({'width':320,'height':650})
            assert m.evaluate('document.documentElement.scrollWidth===innerWidth')
            m.locator('#ghostPrev').tap()
            assert m.locator('#draw .ghost.previous').count()==0
            m.locator('#ghostNext').tap()
            assert not m.locator('#opacity').is_visible()
            print('Mobile: touch toggles, neighbouring frame controls and seam verified at 390 px; 320 px fits without horizontal scrolling.')
            b.close()
    finally:
        server.shutdown()
        server.server_close()

if __name__=='__main__':
    run()
