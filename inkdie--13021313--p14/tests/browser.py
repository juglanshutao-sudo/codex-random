"""Exercise the normal game UI and capture reproducible examples."""
import json, sys, os, shutil
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
out = Path(sys.argv[1]) if len(sys.argv) > 1 else root / 'evidence/v3'
out.mkdir(parents=True, exist_ok=True)
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args): pass
server = ThreadingHTTPServer(('127.0.0.1',0), partial(Quiet,directory=str(root)))
Thread(target=server.serve_forever,daemon=True).start()
proofs = json.loads((root/'evidence/certificates.json').read_text())
keys = {'E':'ArrowRight','N':'ArrowUp','W':'ArrowLeft','S':'ArrowDown'}
with sync_playwright() as driver:
    browser = driver.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium'), args=['--no-sandbox'])
    for label,width,height in [('desktop',1320,880),('mobile',390,844)]:
        ctx=browser.new_context(viewport={'width':width,'height':height},has_touch=label=='mobile',reduced_motion='reduce')
        page=ctx.new_page(); errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto('http://127.0.0.1:%d/'%server.server_port)
        click=lambda query:page.locator(query).click()
        def move(direction):
            if label=='mobile':page.locator('[data-d="'+direction+'"]').tap()
            else:page.keyboard.press(keys[direction])
        def capture(name):
            page.evaluate('scrollTo(0,0)');page.screenshot(path=str(out/(label+name+'.png')))
        capture(''); assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        move('W');assert 'No tile' in page.locator('#notice').inner_text()
        if label=='mobile':page.locator('[data-xy="1,2"]').tap()
        else:move('E')
        assert 'Face 3 picked up vermilion' in page.locator('#notice').inner_text()
        page.reload();assert page.locator('#down').text_content()=='Down / 3'
        click('#undo');assert page.locator('#undo').is_disabled()
        for d in 'EW'*6:move(d)
        assert 'Roll limit' in page.locator('#notice').inner_text();click('#undo');assert page.locator('[data-d="E"]').is_enabled()
        click('#reset');click('#cancel');click('#reset');click('#confirm')
        for d in 'EW':move(d)
        click('#check');click('#hint')
        assert 'Roll north' in page.locator('#hint-text').inner_text()
        assert '6 more rolls' in page.locator('#check-detail').inner_text()
        capture('-route-check');click('#close')
        assert page.locator('#rolls').inner_text().startswith('02')
        for d in 'EW'*4:move(d)
        click('#check');page.get_by_text('No route from',exact=False).wait_for()
        assert not page.locator('#hint').count();click('#close')
        assert page.locator('#rolls').inner_text().startswith('10')
        click('#reset');click('#confirm')
        for idx,(plate,proof) in enumerate(proofs.items()):
            for d in proof['path']:move(d)
            assert 'Plate complete' in page.locator('#notice').inner_text()
            if idx==2:
                capture('-printed')
                if label=='mobile':
                    page.locator('#net').scroll_into_view_if_needed()
                    page.screenshot(path=str(out/'mobile-faces.png'))
            click('#replay');click('[data-route="optimal"]');click('#watch')
            for d in proof['path']:click('#next')
            assert page.locator('#next').is_disabled()
            click('#prev');click('#exit')
            assert page.locator('#continue').is_visible()
            if idx<3:click('#continue')
        click('#library');assert all('Best ' in t for t in page.locator('[data-level] small').all_text_contents());click('#close')
        page.evaluate("localStorage.setItem('inkdie.press.v1','broken')");page.reload()
        assert 'fresh plate' in page.locator('#notice').inner_text()
        assert not errors,errors
        print(label,width,height,'route check, one-step hint, impossible continuation, four optimal paths, proof viewer, reload, broken save, undo, roll limit, reset and library passed')
        ctx.close()
    browser.close()
server.shutdown()
