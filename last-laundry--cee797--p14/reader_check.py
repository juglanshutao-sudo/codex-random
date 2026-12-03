from pathlib import Path
import json
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parent
evidence=root/'evidence'
server=ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=str(root/'edition')))
Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/reader.html'
result=[]
with sync_playwright() as runtime:
    b=runtime.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
    for name,w,h in [('desktop',1280,880),('phone',390,844),('narrow',320,680)]:
        s=b.new_page(viewport={'width':w,'height':h})
        s.goto(url)
        s.evaluate('document.fonts.ready')
        assert s.locator('article').count()==3
        assert s.locator('details[open]').count()==0
        s.screenshot(path=str(evidence/'blind'/f'{name}-reading.png'))
        s.get_by_role('navigation').get_by_text('鱼尾').click()
        s.locator('#p2 summary').focus()
        s.keyboard.press('Enter')
        assert s.locator('#p2 details').get_attribute('open') is not None
        s.locator('#p2 details').scroll_into_view_if_needed()
        s.screenshot(path=str(evidence/'blind'/f'{name}-verso.png'))
        assert s.locator('#p2 details').inner_text().count('这头你拿着。')==2
        metrics=s.evaluate('''() => ({viewport:innerWidth, document_width:document.documentElement.scrollWidth, visible_versos:document.querySelectorAll("details[open]").length, poem_lines_per_stanza:[...document.querySelectorAll(".stanza")].map(p=>Math.round(p.getBoundingClientRect().height/parseFloat(getComputedStyle(p).lineHeight)))})''')
        assert metrics['document_width']==w
        assert set(metrics['poem_lines_per_stanza'])=={4},metrics
        result.append(dict(device=name,**metrics))
        s.close()
    print(b.version)
    b.close()
server.shutdown()
(evidence/'reader-check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
