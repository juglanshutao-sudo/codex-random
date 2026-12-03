"""Independent black-box boundary probes for P10. Optional output directory argument."""
from pathlib import Path
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from playwright.sync_api import sync_playwright
import json,sys,shutil,threading,xml.etree.ElementTree as ET

root=Path(__file__).resolve().parents[1]
dest=Path(sys.argv[1]) if len(sys.argv)>1 else Path('/tmp/understory-review-letter')
dest.mkdir(exist_ok=True,parents=True)
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
serv=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=root))
threading.Thread(target=serv.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{serv.server_port}/'
def rect(l,t,r,b):return [[l,t],[r,t],[r,b],[l,b]]
text='雨。👩🏽‍🌾e\u0301\n'+('木落，叶回到土里。'*17)
sub='山水林间的信'*7
shape=[rect(10,10,470,350),rect(86,40,182,180),rect(220,78,298,161)]
data=dict(format='vessel-poem/1',title='雨页',subtitle=sub,polys=shape,size=13,leading=0,text=text,order='right')
def open_json(p,d):
    p.click('#files')
    p.locator('#file-input').set_input_files({'name':'probe.json','mimeType':'application/json','buffer':json.dumps(d,ensure_ascii=False).encode()})
    p.wait_for_function('!document.querySelector("dialog").open')
def grab(p,ctrl,name):
    with p.expect_download() as r:p.click('#'+ctrl)
    f=dest/name;r.value.save_as(f);return f

with sync_playwright() as w:
 b=w.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
 p=b.new_page(viewport={'width':1320,'height':900});p.goto(url)
 open_json(p,data);assert p.input_value('#poem')==text
 assert p.locator('#export').is_enabled()
 svg=ET.parse(grab(p,'export','boundary.svg')).getroot()
 ns={'s':'http://www.w3.org/2000/svg'}
 spans=svg.findall('.//s:tspan',ns)
 assert ''.join(el.text or '' for el in spans)==text.replace('\n','')
 assert svg.find('s:desc',ns).text==text
 for row in svg.findall('.//s:g[@aria-label="已排诗文"]/s:text',ns):
    y=float(row.get('y'))-13*.82
    for el in row:
        x=float(el.get('x'))
        assert 10<=x-6.5<=x+6.5<=470 and 10<=y<y+13<=350
        for q in shape[1:]:
            l,t=q[0];r,bot=q[2]
            assert x+6.5<=l or x-6.5>=r or y>=bot or y+13<=t
 print('Roundtrip two holes, right-first order, '+str(len(spans))+' graphemes, physical glyph-cell exclusion, newline and ZWJ/combining cluster string conserved.')
 sbox=p.locator('#paper text').nth(0).evaluate('(el)=>({left:el.getBBox().x,right:el.getBBox().x+el.getBBox().width})')
 # Find header reserved label independently from DOM order.
 label=p.locator('#paper text').filter(has_text='器 形 诗 谱').first.evaluate('(el)=>({left:el.getBBox().x,right:el.getBBox().x+el.getBBox().width})')
 print('Subtitle',len(sub),'CJK characters, bbox',sbox,'; label bbox',label,'; page right edge 600.')
 open_json(p,{**data,'polys':[shape[0],rect(10,40,80,70)]})
 assert p.input_value('#poem')==text and '失败' in p.locator('#notice').inner_text()
 # Test normal single-field paste representing a page break copied from a PDF.
 bad='稿首\x0c第二页｜新段落'
 p.fill('#poem',bad)
 print('After form-feed paste: visible==pasted',p.input_value('#poem')==bad,'export enabled',p.locator('#export').is_enabled(),'notice',p.locator('#notice').inner_text())
 p.click('#files')
 read=grab(p,'read','readback.txt').read_text()
 print('TXT exports previous manuscript',read==text,'TXT equals visible paste',read==bad)
 p.locator('dialog [aria-label="关闭"]').click();p.reload()
 print('After reload: old text recovered',p.input_value('#poem')==text)
 mobile=b.new_context(viewport={'width':390,'height':844},has_touch=True,is_mobile=True)
 m=mobile.new_page();m.goto(url);m.locator('#shape').tap();m.locator('#poem').scroll_into_view_if_needed();m.locator('#poem').tap();m.keyboard.insert_text('林字')
 m.locator('#size').scroll_into_view_if_needed()
 print('390x844 typography controls after editing: paper bottom relative to viewport',round(m.locator('#paper').bounding_box()['y']+m.locator('#paper').bounding_box()['height']),'input top',round(m.locator('#size').bounding_box()['y']))
 m.locator('[data-x="2"]').focus();m.keyboard.press('ArrowRight')
 m.locator('#files').tap();doc=json.loads(grab(m,'save','mobile.json').read_text());assert '林字' in doc['text']
 print('Mobile edit + keyboard nudge + JSON download preserved newly typed graphemes.')
 b.close()
serv.shutdown()
