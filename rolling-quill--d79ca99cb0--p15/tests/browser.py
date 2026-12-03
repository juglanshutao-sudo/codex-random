"""Author flow using Chromium. Pass an output directory to retain screenshots."""
import csv, functools, http.server, io, json, pathlib, sys, tempfile, threading, xml.etree.ElementTree as ET
from playwright.sync_api import sync_playwright
root=pathlib.Path(__file__).resolve().parents[1]
dest=pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else pathlib.Path(tempfile.mkdtemp())
dest.mkdir(parents=True,exist_ok=True)
def get_download(p, selector, f):
    with p.expect_download() as promise: p.locator(selector).click()
    promise.value.save_as(f)
def click_summary(p,name):
    p.locator('#'+name+' > summary').click()
class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Handler,directory=str(root)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/index.html'
with tempfile.TemporaryDirectory() as tmp, sync_playwright() as play:
    ds=pathlib.Path(tmp)
    browser=play.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
    ctx=browser.new_context(viewport={'width':1440,'height':900},accept_downloads=True,reduced_motion='reduce')
    p=ctx.new_page()
    errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
    p.goto(url);p.evaluate('document.fonts.ready')
    p.wait_for_selector('#stage path',state='attached')
    initial=p.locator('#pivot').inner_text()
    p.screenshot(path=dest/'desktop.png')
    p.locator('#next').focus();p.keyboard.press('Enter')
    assert p.locator('#pivot').inner_text()!=initial
    p.locator('#play').click();p.wait_for_timeout(200);p.locator('#play').click()
    before=p.locator('#scrub').input_value()
    p.locator('#scrub').focus();p.keyboard.press('ArrowRight')
    assert p.locator('#scrub').input_value()!=before
    print('keyboard contact step / playback pause / seek passed')
    p.locator('#nibs button').nth(2).click()
    p.locator('#px').fill('-16.75');p.locator('#px').press('Tab')
    click_summary(p,'shape')
    custom='0,0\n14,1\n20,8\n17,17\n8,23\n-4,13'
    p.locator('#verts').fill(custom);p.locator('#cycles').fill('3');p.locator('#apply').click()
    assert '18 次' in p.locator('#totalEvents').inner_text()
    p.locator('#verts').fill('0,0\n2,3\n2,0\n0,3');p.locator('#apply').click()
    assert '凸' in p.locator('#status').inner_text() and '18 次' in p.locator('#totalEvents').inner_text()
    p.locator('#verts').fill(custom);p.locator('#apply').click()
    p.locator('#add').click();assert p.locator('#add').is_disabled()
    p.locator('#remove').click()
    click_summary(p,'editions')
    p.locator('#title').fill('独立六角试版');p.locator('#title').press('Tab')
    get_download(p,'#save',ds/'work.json')
    d=json.loads((ds/'work.json').read_text())
    assert len(d['vertices'])==6 and d['pens'][2]['at'][0]==-16.75 and d['cycles']==3
    click_summary(p,'contacts')
    get_download(p,'#csv',ds/'ledger.csv')
    rows=list(csv.DictReader(io.StringIO((ds/'ledger.csv').read_text())))
    assert len(rows)==18 and rows[0]['vertex']=='2' and rows[-1]['vertex']=='1'
    get_download(p,'#export',ds/'before.svg')
    p.reload();assert p.locator('#workName').inner_text()==d['title']
    p.locator('#file').set_input_files({'name':'broken.json','mimeType':'application/json','buffer':b'{"version":0}'})
    p.wait_for_function("document.querySelector('#status').className==='error'")
    assert p.locator('#workName').inner_text()==d['title']
    click_summary(p,'editions');p.locator('#preset').select_option('1')
    assert p.locator('#workName').inner_text()=='折鹭'
    p.locator('#file').set_input_files(ds/'work.json')
    p.wait_for_function("document.querySelector('#workName').textContent==='独立六角试版'")
    get_download(p,'#export',ds/'after.svg')
    assert (ds/'before.svg').read_bytes()==(ds/'after.svg').read_bytes()
    assert len(ET.parse(ds/'after.svg').findall('.//{http://www.w3.org/2000/svg}path'))==7
    p.locator('#art').click();click_summary(p,'contacts')
    p.screenshot(path=dest/'custom-proof.png')
    print('custom 6-vertex artwork / 3 cycles / 7 pens; rejected self-crossing shape and malformed import; autosave reload + JSON reopen produced byte-identical SVG; 18 CSV records')
    mobile=browser.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,device_scale_factor=1)
    page=mobile.new_page();page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto(url);page.evaluate('document.fonts.ready')
    page.locator('#next').tap()
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    page.screenshot(path=dest/'mobile.png')
    page.locator('#nibs button').nth(1).tap()
    pen=page.locator('#rig [data-pen="1"]');pen.scroll_into_view_if_needed()
    bb=pen.bounding_box();x=bb['x']+bb['width']/2;y=bb['y']+bb['height']/2
    initial=page.locator('#px').input_value()
    cdp=mobile.new_cdp_session(page)
    cdp.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x,'y':y}]})
    cdp.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':x+16,'y':y+11}]})
    cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]})
    assert page.locator('#px').input_value()!=initial
    page.reload();page.locator('#nibs button').nth(1).tap();assert page.locator('#px').input_value()!=initial
    page.locator('#shape summary').tap()
    page.locator('#apply').scroll_into_view_if_needed();page.screenshot(path=dest/'mobile-editor.png')
    assert not errors,errors
    print('390 × 844 touch / moving a pen / persisted coordinate / no horizontal overflow; page errors:',errors)
    browser.close()
