"""Serve local files on the loopback interface. Optionally pass a capture subfolder."""
from pathlib import Path
import json,sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
out=root/'evidence'/(sys.argv[1] if len(sys.argv)>1 else 'v3')
out.mkdir(parents=True,exist_ok=True)
class Serve(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Serve,directory=str(root)))
Thread(target=server.serve_forever,daemon=True).start()
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
    errors=[]
    for name,w,h in [('desktop',1360,900),('mobile',390,844)]:
        ctx=browser.new_context(viewport={'width':w,'height':h},has_touch=name=='mobile',is_mobile=name=='mobile')
        page=ctx.new_page();page.on('pageerror',lambda exc:errors.append(str(exc)))
        page.goto(f'http://127.0.0.1:{server.server_port}/index.html')
        page.locator('#new').click();page.locator('#seed').fill('post');page.locator('#new-form button').click()
        assert page.locator('#claim-title').inner_text()=='Two ones.'
        page.evaluate('scrollTo(0,0)')
        assert page.locator('#inspect').bounding_box()['y']+page.locator('#inspect').bounding_box()['height']<=h
        if name=='mobile':
            assert page.locator('#inspection-help').bounding_box()['y']<page.locator('#challenge').bounding_box()['y']
        assert 'Two seals per match' in page.locator('#inspection-help').inner_text()
        assert 'keep your turn' in page.locator('#inspection-help').inner_text()
        page.screenshot(path=out/(name+'.png'))
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        page.locator('#rules').click();assert page.locator('dialog').is_visible();page.keyboard.press('Escape')
        page.locator('#inspect').click();assert '1 / 2 seals' in page.locator('#inspect').inner_text()
        assert page.locator('#rival .die').count()==1
        assert page.locator('#claim-title').inner_text()=='Two ones.'
        assert page.locator('#challenge').is_enabled()
        page.evaluate('scrollTo(0,0)')
        page.screenshot(path=out/(name+'-inspected.png'))
        before=page.evaluate('localStorage.getItem("brassbluff.record.v1")')
        page.reload()
        assert page.evaluate('localStorage.getItem("brassbluff.record.v1")')==before
        page.locator('#inspect').click();assert page.locator('#inspect').is_disabled()
        page.locator('#new').click();page.locator('#record').fill('{"moves":[{}]}');page.locator('#load').click()
        assert page.locator('#error').inner_text().startswith('Invalid record')
        page.locator('#close').click()
        page.locator('#qty').select_option('3');page.locator('#face').select_option('5');page.locator('#bid').click()
        steps=0
        saw_odds=False
        while page.locator('#turn-label').inner_text()!='MATCH CLOSED':
            if page.locator('#advance').count():
                if not saw_odds:
                    page.locator('.odds summary').click()
                    assert 'fair' in page.locator('.odds[open]').inner_text()
                    page.screenshot(path=out/(name+'-debrief.png'))
                    saw_odds=True
                page.locator('#advance').click()
            elif page.locator('#challenge').count():page.locator('#challenge').click()
            else:page.locator('#bid').click()
            steps+=1
            assert steps<80
        assert saw_odds
        page.evaluate('scrollTo(0,0)')
        page.screenshot(path=out/(name+'-settled.png'))
        page.locator('#ledger').click()
        with page.expect_download() as dl:page.locator('#export').click()
        replay=json.loads(Path(dl.value.path()).read_text())
        (out/'sample-match.json').write_text(json.dumps(replay,indent=2)+'\n')
        assert len(replay['moves'])>=5
        page.locator('#playback').click();assert page.locator('#back').is_disabled()
        for _ in replay['moves']:page.locator('#forward').click()
        assert page.locator('#forward').is_disabled()
        page.locator('#return').click();assert page.locator('#turn-label').inner_text()=='MATCH CLOSED'
        page.locator('#new').click();page.locator('#record').fill(json.dumps(replay));page.locator('#load').click()
        assert page.locator('#turn-label').inner_text()=='MATCH CLOSED'
        legacy=(root/'evidence/v1/sample-match.json').read_text()
        page.locator('#new').click();page.locator('#record').fill(legacy);page.locator('#load').click()
        page.reload()
        assert page.locator('#round-number').inner_text()=='04'
        assert page.locator('#claim-title').inner_text()=='Two fours.'
        assert 'Counted 3' in page.locator('.result-line').inner_text()
        assert page.locator('#response h3').inner_text()=='The Rook prevails.'
        print(name,w,h,'seed post, completed',len(replay['moves']),'decisions; resume, limits, import/export, replay OK')
        ctx.close()
    assert not errors,errors
    browser.close()
