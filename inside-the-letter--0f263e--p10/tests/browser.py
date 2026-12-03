"""Real Chromium input paths, screenshots, and exported print validation."""
import json, os, shutil, threading
import xml.etree.ElementTree as ET
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=ROOT))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
dest=Path(os.environ.get('OUTPUT_DIR',ROOT/'evidence')); dest.mkdir(parents=True,exist_ok=True)
arts=dest/'products';arts.mkdir(exist_ok=True)
def at(page,x,y):
    return page.eval_on_selector('#art','(el,v)=>{let q=new DOMPoint(...v).matrixTransform(el.getScreenCTM());return [q.x,q.y]}',[x,y])
def coords(page,x,y):
    return page.locator('#paper').evaluate('(el,p)=>{const r=el.getBoundingClientRect();return [p[0]-r.left,p[1]-r.top]}',at(page,x,y))
def click_at(page,x,y,touch=False):
    a,b=coords(page,x,y);el=page.locator('#paper')
    (el.tap if touch else el.click)(position={'x':a,'y':b})
def getdoc(page):return page.evaluate('JSON.parse(localStorage.getItem("inside-the-letter/1"))')
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium') or shutil.which('google-chrome'),args=['--no-sandbox','--disable-dev-shm-usage'])
    ctx=browser.new_context(viewport={'width':1360,'height':900},accept_downloads=True)
    p=ctx.new_page(); errors=[]
    p.on('pageerror',lambda e:errors.append(str(e)));p.goto(url);p.evaluate('document.fonts.ready')
    assert p.locator('#export').is_enabled(),p.locator('#counts').inner_text()
    p.screenshot(path=dest/'desktop.png',full_page=True)
    for i in range(3):
        p.select_option('#preset',str(i));assert p.locator('#export').is_enabled()
        with p.expect_download() as d:p.click('#export')
        printfile=arts/f'plate-{i+1}.svg';d.value.save_as(printfile)
        root=ET.parse(printfile).getroot();ns={'s':'http://www.w3.org/2000/svg'}
        title=p.input_value('#title');text=p.input_value('#poem')
        assert root.find('s:title',ns).text==title and root.find('s:desc',ns).text==text
        placed=''.join(e.text or '' for e in root.findall('.//s:tspan',ns));assert placed==text
        assert root.find('s:style',ns).text.startswith('@font-face')
        view=ctx.new_page()
        view.route('**/downloaded-proof.svg',lambda route:route.fulfill(content_type='image/svg+xml',body=printfile.read_bytes()))
        view.goto(url+'downloaded-proof.svg');assert view.locator('svg').count()==1;view.close()
    p.select_option('#preset','0');p.click('#shape');p.click('#hole')
    for x,y in [(170,180),(205,180),(197,207)]:click_at(p,x,y)
    p.click('#finish');assert len(getdoc(p)['polys'])==3,p.locator('#notice').inner_text()
    a,b=at(p,170,180);c,d=at(p,166,185);p.mouse.move(a,b);p.mouse.down();p.mouse.move(c,d,steps=5);p.mouse.up()
    assert getdoc(p)['polys'][2][0]==[166,185],getdoc(p)['polys'][2]
    p.click('#add-node');assert len(getdoc(p)['polys'][2])==4;p.click('#undo');assert len(getdoc(p)['polys'][2])==3
    p.click('#redo');p.select_option('#node','2,0');p.click('#del-hole');assert len(getdoc(p)['polys'])==2
    p.click('#outline')
    for x,y in [(60,40),(419,40),(419,313),(60,313)]:click_at(p,x,y)
    p.click('#finish');assert len(getdoc(p)['polys'])==1
    p.click('#hole')
    for x,y in [(180,111),(282,111),(282,246),(180,246)]:click_at(p,x,y)
    p.click('#finish');p.select_option('#order','right')
    poem='我在信纸上留下一扇窗。\n“风来过吗？”\n'+('今天，壶里又多了一片雨。'*180)
    p.fill('#poem',poem);assert p.locator('#export').is_disabled()
    p.click('#overflow-label');assert p.locator('#tail').inner_text()
    p.fill('#poem','我在信纸上留下一扇窗。\n“风来过吗？”\n窗回答，用薄雾。');p.fill('#title','留一扇窗');p.click('#fit');assert p.locator('#export').is_enabled()
    p.click('#files')
    for ctrl,file in [('save','edited-project.json'),('read','reading.txt')]:
        with p.expect_download() as d:p.click('#'+ctrl)
        d.value.save_as(arts/file)
    state=json.loads((arts/'edited-project.json').read_text());assert state['text']==(arts/'reading.txt').read_text()
    p.locator('dialog button[aria-label="关闭"]').click();p.reload();assert p.input_value('#poem')==state['text']
    p.select_option('#preset','1');p.click('#files');p.locator('#file-input').set_input_files(arts/'edited-project.json');p.wait_for_function('!document.querySelector("dialog").open')
    assert getdoc(p)==state
    p.click('#files');p.locator('#file-input').set_input_files({'name':'broken.json','mimeType':'application/json','buffer':b'{}'});p.wait_for_function('!document.querySelector("dialog").open')
    assert getdoc(p)==state and '失败' in p.locator('#notice').inner_text()
    p.click('#shape');p.locator('[data-x="2"]').click();old=getdoc(p)['polys'][0][0];p.keyboard.press('ArrowRight');assert getdoc(p)['polys'][0][0][0]==old[0]+2
    mobile=browser.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,device_scale_factor=1)
    m=mobile.new_page();m.goto(url);m.evaluate('document.fonts.ready');m.locator('#shape').tap();m.locator('#hole').tap()
    for x,y in [(155,170),(195,170),(191,207)]:click_at(m,x,y,True)
    m.locator('#finish').tap();assert len(getdoc(m)['polys'])==3
    m.evaluate('scrollTo(0,0)');m.screenshot(path=dest/'mobile-edited.png',full_page=True)
    assert m.evaluate('document.documentElement.scrollWidth===innerWidth')
    assert not errors,errors
    print('PASS Chromium',browser.version,'desktop input, three searchable SVG downloads + SVG viewer, outline + hole, drag, undo/redo, typography, saved JSON reopened, invalid JSON recoverable, raw TXT, keyboard; mobile touch hole + viewport.')
    browser.close()
server.shutdown()
