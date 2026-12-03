"""Exercise user-visible controls. Use a new output directory."""
from pathlib import Path
import sys,json, xml.etree.ElementTree as ET
from playwright.sync_api import sync_playwright
import fitz
base=Path(__file__).resolve().parents[1]
dest=Path(sys.argv[1]);dest.mkdir(parents=True,exist_ok=False)
from PIL import Image
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from functools import partial
from threading import Thread
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(base)))
Thread(target=server.serve_forever,daemon=True).start()
with sync_playwright() as run:
 browser=run.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
 page=browser.new_page(viewport={'width':1360,'height':900},device_scale_factor=1)
 errors=[];page.on('pageerror',lambda err:errors.append(str(err)));page.goto('http://127.0.0.1:'+str(server.server_port)+'/index.html');page.wait_for_selector('#status b')
 def txt(s):return page.locator(s).inner_text()
 def hole(x,y):
  q=page.locator('#board').evaluate("""(el,pt)=>{const p=new DOMPoint(43+30*(document.querySelector('#back').getAttribute('aria-pressed')==='true'?Number(document.querySelector('#dim').innerText.split(' ')[0])-1-pt[0]:pt[0]),43+30*pt[1]).matrixTransform(el.getScreenCTM());return [p.x,p.y]}""",[x,y]);page.mouse.click(*q)
 def download(sel,path):
  with page.expect_download() as dl:page.locator(sel).click()
  dl.value.save_as(dest/path)
 page.screenshot(path=str(dest/'desktop.png'))
 assert txt('#status b')=='网络相符'
 page.select_option('#examples','1');page.locator('[data-fault="0"]').click()
 assert all(w in txt('#witness') for w in ['W1','W2','W3','W4'])
 page.screenshot(path=str(dest/'witness.png'));page.locator('#back').click()
 assert '水平镜像' in txt('#face')
 page.select_option('#examples','0');page.locator('[data-tool="cut"]').click();hole(8,1)
 assert '冲突' in txt('#status b');page.locator('#undo').click();assert txt('#status b')=='网络相符'
 page.locator('[data-tool="select"]').click();hole(3,1);hole(4,1);assert 'B05' in txt('#parts')
 page.locator('#board').focus();page.keyboard.press('ArrowRight');assert txt('#coord')=='B06';page.keyboard.press('Control+z')
 page.locator('#back').click();page.locator('[data-tool="cut"]').click();hole(8,1);assert '冲突' in txt('#status b');page.keyboard.press('Control+z');page.locator('#front').click()
 page.locator('#new').click();page.fill('#name','复开用例');page.locator('#form button').click()
 page.locator('[data-tool="part"]').click();page.fill('#refid','RX');page.fill('#n1','A');page.fill('#n2','B');page.locator('#form button').click();hole(1,1);hole(1,4)
 assert 'RX' in txt('#parts');page.locator('[data-tool="wire"]').click();hole(5,1);hole(5,4);assert '冲突' in txt('#status b')
 page.locator('[data-tool="erase"]').click();hole(5,1);assert txt('#status b')=='网络相符'
 download('#save','roundtrip.json');page.locator('#examples').select_option('2');assert 'Mega' in txt('#title') and '4 个设计网络' in txt('#status')
 page.set_input_files('#file',str(dest/'roundtrip.json'));page.wait_for_function("document.querySelector('#title').textContent==='复开用例'")
 page.reload();assert txt('#title')=='复开用例' and 'RX' in txt('#parts')
 page.locator('#examples').select_option('0');page.locator('#export').click()
 download('[data-sheet="0"]','front.svg');download('[data-sheet="1"]','back.svg');download('#pdf','workorder.pdf');download('#csv','cuts.csv')
 page.locator('#close').click()
 for key in ['front','back']:
  root=ET.parse(dest/(key+'.svg')).getroot();assert root.attrib['width']=='210mm'
  ns={'s':'http://www.w3.org/2000/svg'}
  pts={e.get('data-pad'):(float(e.get('cx')),float(e.get('cy'))) for e in root.findall('.//s:circle[@data-pad]',ns)}
  if key=='front':front=pts
  else:back=pts
 assert len(front)==144==len(back)
 assert all(front[k][0]+back[k][0]==front['0,0'][0]+front['15,0'][0] and front[k][1]==back[k][1] for k in front)
 import re,math
 g=root.find('s:g',ns);scale=float(re.search(r'scale\(([^)]+)',g.get('transform')).group(1))
 pitch=abs(front['1,0'][0]-front['0,0'][0])*scale
 assert math.isclose(pitch,2.54)
 pdf=fitz.open(dest/'workorder.pdf');assert len(pdf)==2
 for i,pg in enumerate(pdf):
  assert abs(pg.rect.width/72*25.4-210)<.02 and abs(pg.rect.height/72*25.4-297)<.02
  pix=pg.get_pixmap(matrix=fitz.Matrix(1.2,1.2));pix.save(dest/('sheet-'+str(i+1)+'.png'))
 # Verify the actual rasterized PDF ruler (50 mm line at y=278 mm).
 pg=pdf[0];pix=pg.get_pixmap(matrix=fitz.Matrix(3,3));im=Image.frombytes('RGB',(pix.width,pix.height),pix.samples)
 mm=72*3/25.4; yy=round(278*mm);xs=[x for x in range(int(14*mm),int(70*mm)) if min(im.getpixel((x,yy)))<120]
 assert xs; ruler=(max(xs)-min(xs))/mm;assert abs(ruler-50)<.45
 page.set_viewport_size({'width':390,'height':844});page.screenshot(path=str(dest/'mobile.png'),full_page=True)
 assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
 page.locator('#back').click();page.locator('#board').focus();page.keyboard.press('ArrowLeft');page.keyboard.press('Space')
 assert not errors,errors
 print(json.dumps({'browser':'Chromium','actions':['new','place','move','wire','erase','cut front/back','undo','keyboard','open','save','reload','witness','real board','exports','mobile'], 'errors':errors,'front_back_centers':len(front),'pitch_mm_svg':pitch,'calibration_mm_pdf_raster':round(ruler,3),'pdf_pages':len(pdf),'pdf_page_mm':[210,297]},ensure_ascii=False,indent=2))
 browser.close()
server.shutdown()
