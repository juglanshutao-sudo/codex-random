"""Exercise the locally served application using development-only Playwright and Chromium."""
import argparse
import json
import math
import os
from pathlib import Path
from functools import partial
from threading import Thread
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):
        pass

def verify(capture):
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=ROOT))
    Thread(target=server.serve_forever,daemon=True).start()
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH','/usr/bin/chromium'),args=['--no-sandbox'])
        for name,w,h,mobile in [('desktop',1280,870,False),('mobile',390,844,True)]:
            page=browser.new_page(viewport={'width':w,'height':h},device_scale_factor=1,is_mobile=mobile,has_touch=mobile,reduced_motion='reduce')
            errors=[]
            page.on('pageerror',lambda error:errors.append(str(error)))
            page.goto(f'http://127.0.0.1:{server.server_port}/')
            page.wait_for_function("document.querySelector('#surface').width > 300")
            if capture:page.screenshot(path=ROOT/'evidence'/f'{name}.png',full_page=True)
            assert page.locator('#endpoint').inner_text()=='I → II'
            before=page.locator('#surface').evaluate('(c)=>c.toDataURL()')
            page.locator('#height').select_option('1')
            assert before!=page.locator('#surface').evaluate('(c)=>c.toDataURL()')
            assert page.locator('#reading').inner_text().startswith('Sheet II')
            if capture and not mobile:page.screenshot(path=ROOT/'evidence'/'imaginary-height.png',full_page=True)
            page.locator('#height').select_option('0')
            page.locator('#studies').select_option('double')
            assert page.locator('#winding').inner_text()=='+2' and page.locator('#endpoint').inner_text()=='I → I'
            page.locator('#sheet2').click();assert page.locator('#endpoint').inner_text()=='II → II'
            page.locator('#play').click();page.wait_for_timeout(100);page.locator('#play').click()
            assert 0<int(page.locator('#percent').inner_text()[:-1])<100
            page.locator('#position').focus();page.keyboard.press('End')
            assert page.locator('#percent').inner_text()=='100%'
            page.locator('#notes').click();assert page.locator('dialog').is_visible();page.keyboard.press('Escape')
            pad=page.locator('#pad');pad.scroll_into_view_if_needed();b=pad.bounding_box()
            cx=b['x']+b['width']/2;cy=b['y']+b['height']/2;r=b['height']*.26
            pts=[(cx+r*math.cos(i*math.tau/30),cy+r*math.sin(i*math.tau/30)) for i in range(31)]
            if mobile:
                cdp=page.context.new_cdp_session(page)
                for i,(x,y) in enumerate(pts):
                    cdp.send('Input.dispatchTouchEvent',{'type':'touchStart' if i==0 else 'touchMove','touchPoints':[{'x':x,'y':y}]})
                cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]})
            else:
                page.mouse.move(*pts[0]);page.mouse.down()
                for pt in pts[1:]:page.mouse.move(*pt)
                page.mouse.up()
            assert page.locator('#winding').inner_text()=='-1' and page.locator('#endpoint').inner_text()=='II → I'
            with page.expect_download() as downloaded:page.locator('#save').click()
            doc=json.loads(Path(downloaded.value.path()).read_text())
            assert doc['name']=='Hand-drawn path' and doc['points'][0]==doc['points'][-1]
            page.reload();assert page.locator('#winding').inner_text()=='-1'
            page.locator('#file').set_input_files(str(ROOT/'examples/island.json'))
            assert page.locator('#winding').inner_text()=='0'
            page.locator('#file').set_input_files({'name':'saved.json','mimeType':'application/json','buffer':json.dumps(doc).encode()})
            assert page.locator('#winding').inner_text()=='-1'
            bad={**doc,'points':[[1,0],[-1,0]]}
            page.locator('#file').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':json.dumps(bad).encode()})
            assert page.locator('#endpoint').inner_text()=='Undefined' and page.locator('#winding').inner_text()=='—'
            page.locator('#file').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':b'{bad'})
            assert 'Could not open' in page.locator('#notice').inner_text() and page.locator('#endpoint').inner_text()=='Undefined'
            if not mobile:
                page.locator('#studies').select_option('rosette')
                pad.scroll_into_view_if_needed();b=pad.bounding_box()
                x=b['x']+5;y=b['y']+b['height']/2-25
                page.mouse.move(x,y);page.mouse.down();page.mouse.move(x+20,y,steps=8);page.mouse.up()
                assert page.locator('#state').inner_text()=='OPEN PATH'
                saved=page.evaluate("JSON.parse(localStorage.getItem('sheet-moth.trace.v1'))")
                assert saved['points'][0][0]<-1.55 and saved['points'][-1][0]>saved['points'][0][0]
                print('Left-edge regression captured',len(saved['points']),'points from',saved['points'][0],'to',saved['points'][-1])
            assert page.evaluate('document.documentElement.scrollWidth === innerWidth') and not errors
            print(name,w,h,'both height projections, linked sheet/root reading, preset 0/1/2, sheet II, replay pause/scrub, dialog, real clockwise pen, JSON round trip, reload, guard and rejected import passed.')
            page.close()
        browser.close()
    server.shutdown()

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--capture',action='store_true');verify(parser.parse_args().capture)
