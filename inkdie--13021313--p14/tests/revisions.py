"""Regression tests for damaged progress and feedback at a printing mark."""
from functools import partial
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from pathlib import Path
from threading import Thread
import json,shutil,sys,os
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[1]
out=Path(sys.argv[1]) if len(sys.argv)>1 else root/'evidence/v2'
out.mkdir(parents=True,exist_ok=True)
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
srv=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=root))
Thread(target=srv.serve_forever,daemon=True).start()
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
    for w in [320,390,1320]:
        page=b.new_page(viewport={'width':w,'height':844},has_touch=True)
        errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto(f'http://127.0.0.1:{srv.server_port}/')
        def load(book):
            page.evaluate("(v)=>localStorage.setItem('inkdie.press.v1',v)",json.dumps(book));page.reload()
        for key in ['runs','best']:
            for bad in [True,[],3,'bad',None]:
                load({**{'plate':0,'runs':{},'best':{}},key:bad})
                assert 'fresh plate' in page.locator('#notice').inner_text()
                page.locator('[data-d="E"]').tap();page.reload()
                assert page.locator('#down').text_content()=='Down / 3'
        for route,copy in [('NENEES','Face 3 is dry'),('ENEE','This mark needs face 3'),('ENNESE','Plate complete')]:
            load({'plate':0,'runs':{},'best':{}})
            for d in route:page.locator('[data-d="'+d+'"]').tap()
            assert copy in page.locator('#notice').inner_text()
            assert int(page.locator('#rolls').inner_text().split('/')[0])==len(route)
            if route=='NENEES' and w==390:page.screenshot(path=str(out/'mobile-dry.png'))
        face=page.locator('#board text').filter(has_text='F3').first
        pixels=face.evaluate("(e)=>Number(e.getAttribute('font-size'))*e.getScreenCTM().a")
        direction=page.locator('.face small').first.evaluate("e=>parseFloat(getComputedStyle(e).fontSize)")
        strip=page.locator('#goal-strip').evaluate("e=>parseFloat(getComputedStyle(e).fontSize)")
        assert pixels>=10 and strip>=14
        if w<760: assert direction>=9
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        assert not errors,errors
        print(f'{w}px: 10 malformed structures recover through roll and reload; dry/wrong/complete paths pass; mark face {pixels:.2f}px, net label {direction:.1f}px, target strip {strip:.0f}px')
        page.close()
    b.close()
srv.shutdown()
