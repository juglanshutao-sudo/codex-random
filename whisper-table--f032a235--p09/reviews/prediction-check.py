"""Exercise 18 forecasts on an independently propagated seating order."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
import shutil,sys
from playwright.sync_api import sync_playwright

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass

names=['Alma','Iris','Felix','Cleo','Jude','Milo']
cases=[('first-toast',['...','+..','-.+','-+.','.++','++-'],[1,4]),
       ('after-dusk',['...','---','.-+','+.+','-+-','++-'],[2,3]),
       ('last-course',['...','+-+','--+','++.','--+','.+-'],[4,5])]
seats=[0,5,2,3,4,1]
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=sys.argv[1]))
Thread(target=server.serve_forever,daemon=True).start()
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=shutil.which("chromium"))
    page=browser.new_page(viewport={'width':390,'height':844},has_touch=True)
    page.goto('http://127.0.0.1:'+str(server.server_port))
    for level,dirs,sources in cases:
        for topic,source in enumerate(sources):
            page.locator('#level').select_option(level)
            page.locator('.seat').nth(1).click()
            page.locator('.seat').nth(5).click()
            if not page.locator('#study').evaluate('el=>el.open'):
                page.locator('#study summary').click()
            page.locator('#trace-topic').select_option(str(topic))
            present=source; visited={source}; seq=[]
            for beat in range(3):
                move=dirs[present][beat] if present is not None else '.'
                answer='hold'
                if move!='.':
                    target=seats[(seats.index(present)+(1 if move=='+' else -1))%6]
                    answer=str(target)
                    present=None if target in visited else target
                    visited.add(target)
                page.locator('#guess').select_option(answer)
                page.locator('#reveal').click()
                message=page.locator('#prediction-result').inner_text()
                assert message.startswith('Correct.'),(level,topic,beat,answer,message)
                seq.append(names[int(answer)] if answer!='hold' else answer)
            assert not page.locator('#predict').is_visible()
            assert page.locator('#history li').count()==4
            print(level,topic,seq)
    browser.close()
server.shutdown()
