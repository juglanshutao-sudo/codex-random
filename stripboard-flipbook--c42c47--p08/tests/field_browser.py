"""Render real exports and compare the PDF image on each page against the saved SVG."""
from pathlib import Path
from functools import partial
from threading import Thread
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
import base64, io, json, re, sys, csv
import xml.etree.ElementTree as ET
from PIL import Image, ImageChops, ImageStat
from playwright.sync_api import sync_playwright
import fitz
base=Path(__file__).resolve().parents[1]
dest=Path(sys.argv[1]);dest.mkdir(parents=True,exist_ok=False)
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(base)))
Thread(target=server.serve_forever,daemon=True).start()
out={'cases':{},'mobile':[]};ns={'s':'http://www.w3.org/2000/svg'}
with sync_playwright() as run:
 browser=run.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
 page=browser.new_page(viewport={'width':1300,'height':880});errors=[]
 page.on('pageerror',lambda err:errors.append(str(err)))
 page.goto('http://127.0.0.1:'+str(server.server_port));page.wait_for_selector('#status b')
 def txt(sel):return page.locator(sel).inner_text()
 def pick(n):page.select_option('#examples',str(n))
 def go(addr):
  page.fill('#find-hole',addr);page.locator('#find-form button').click()
  assert txt('#coord')==addr
 def dl(sel,path):
  with page.expect_download() as d:page.locator(sel).click()
  d.value.save_as(path)
 def save_reload(directory):
  dl('#save',directory/'project.json')
  page.select_option('#examples','2')
  page.set_input_files('#file',str(directory/'project.json'))
  page.wait_for_function("document.querySelector('#msg').textContent.includes('已打开')")
  page.reload();page.wait_for_selector('#status b')
 def case(name,state,codes,mode=None):
  where=dest/name;where.mkdir()
  if mode=='reopen':save_reload(where)
  assert state in txt('#status b')
  if state!='网络相符':page.locator('[data-fault="0"]').click()
  page.locator('#export').click();dl('#pdf',where/'workorder.pdf');dl('#csv',where/'cuts.csv')
  count=page.locator('[data-sheet]').count()
  for i in range(count):dl('[data-sheet="'+str(i)+'"]',where/('page-'+str(i+1)+'.svg'))
  page.locator('#close').click()
  with (where/'cuts.csv').open(encoding='utf-8-sig') as cf:rows=list(csv.DictReader(cf))
  assert state in rows[0]['检查状态']
  doc=fitz.open(where/'workorder.pdf');assert len(doc)==count
  if name!='long-table':
   pairs=[]
   for idx,pg in enumerate(doc):
    sp=where/('page-'+str(idx+1)+'.svg');root=ET.parse(sp).getroot();text=' '.join(root.itertext())
    assert state in text and all(c in text for c in codes),(name,idx,codes,text)
    assert rows[0]['工程指纹'] in text
    # Independent render of the on-disk SVG. Compare against the JPEG actually embedded in the downloaded PDF.
    uri='data:image/svg+xml;base64,'+base64.b64encode(sp.read_bytes()).decode()
    bitmap=page.evaluate("""async src=>{const im=new Image();im.src=src;await im.decode();const c=document.createElement('canvas');c.width=1240;c.height=1754;c.getContext('2d').drawImage(im,0,0,c.width,c.height);return c.toDataURL('image/png').split(',')[1];}""",uri)
    expected=Image.open(io.BytesIO(base64.b64decode(bitmap))).convert('RGB')
    actual=Image.open(io.BytesIO(doc.extract_image(pg.get_images()[0][0])['image'])).convert('RGB').resize(expected.size,Image.Resampling.LANCZOS)
    box=(95,270,1145,440)
    err=round(sum(ImageStat.Stat(ImageChops.difference(actual.crop(box),expected.crop(box))).mean)/3,3)
    assert err<9,(name,idx,err)
    pairs.append(err)
    if idx==0 and name=='three-faults' or idx==2 and name in ['open','three-faults']:
     actual.resize((744,1052)).save(where/('proof-'+str(idx+1)+'.png'))
   out['cases'][name]={'pages':count,'state':state,'all_pages_have':codes,'pdf_svg_status_pixel_MAE':pairs,'fingerprint':rows[0]['工程指纹']}
  else:
   for idx in range(count):
    s=' '.join(ET.parse(where/('page-'+str(idx+1)+'.svg')).getroot().itertext())
    assert state in s and all(c in s for c in codes)
   out['cases'][name]={'pages':count,'state':state,'assembly_continuation':True}
  return where
 pick(0);clean=case('clean','网络相符',[])
 pick(0);page.locator('#back').click();page.locator('[data-tool="cut"]').click();go('B09');page.keyboard.press('Enter')
 short=case('short','1 项冲突',['IN A','IN B','B04','B12'],'reopen')
 pick(0);page.locator('[data-tool="erase"]').click();go('E14');page.keyboard.press('Enter')
 opened=case('open','1 项冲突',['断开','MIX','E04','G15'],'reopen')
 assert all(x in (opened/'page-3.svg').read_text() for x in ['G15','C02','E04','E12','E09','岛 1','岛 2'])
 pick(1);mixed=case('three-faults','3 项冲突',['短接','IN A','IN B','MIX','GND','B04','E04'],'reopen')
 data=''.join(p.read_text() for p in sorted(mixed.glob('page-*.svg'))[2:])
 assert all(w in data for w in ['W1','W2','W3','W4'])
 # More than 12 part/wire records forces a face-sheet continuation.
 test=json.loads((mixed/'project.json').read_text());test['name']='续表校验'
 for i in range(9):test['parts'].append({'id':'T'+str(i),'value':'同网测试端','pins':[{'at':[i,8],'net':'TEST'}]})
 long_file=dest/'long.json';long_file.write_text(json.dumps(test,ensure_ascii=False))
 page.set_input_files('#file',str(long_file));page.wait_for_function("document.querySelector('#title').textContent==='续表校验'")
 long=case('long-table','3 项冲突',['F1','B04'])
 assert '续表' in (long/'page-2.svg').read_text()
 # Face and copper alignment and the 50 mm ruler from the final actual print output.
 front,back=[ET.parse(clean/('page-'+str(i)+'.svg')).getroot() for i in (1,2)]
 def pads(r):return {n.get('data-pad'):(float(n.get('cx')),float(n.get('cy'))) for n in r.findall('.//s:circle[@data-pad]',ns)}
 a,b=pads(front),pads(back);assert len(a)==len(b)==144
 assert all(a[k][0]+b[k][0]==536 and a[k][1]==b[k][1] for k in a)
 scale=float(re.search(r'scale\(([^)]+)',front.find('s:g',ns).get('transform')).group(1))
 assert abs((a['1,0'][0]-a['0,0'][0])*scale-2.54)<1e-8
 with fitz.open(clean/'workorder.pdf') as pdf:
  pg=pdf[0];pix=pg.get_pixmap(matrix=fitz.Matrix(3,3));im=Image.frombytes('RGB',(pix.width,pix.height),pix.samples)
  mm=3*72/25.4;xs=[x for x in range(int(14*mm),int(70*mm)) if min(im.getpixel((x,round(278*mm))))<120]
  ruler=(max(xs)-min(xs))/mm;assert abs(ruler-50)<.45
 out['print']={'mirrored_centers':144,'pitch_mm':2.54,'ruler_mm':round(ruler,3)}
 # Visible targets on small screens, including opposite extremes and pin links from the assembly list.
 pick(0);page.set_viewport_size({'width':390,'height':844})
 for face in ['front','back']:
  page.locator('#'+face).click()
  for addr in ['B01','H15','H16','A01']:
   go(addr)
   r=page.locator('#board [data-pad="'+str(int(addr[1:])-1)+','+str(ord(addr[0])-65)+'"]').bounding_box()
   clip=page.locator('#pan').bounding_box();center=r['x']+r['width']/2
   assert clip['x']<=center<=clip['x']+clip['width']
   out['mobile'].append([face,addr,round(center),txt('#viewport-note')])
  page.locator('[data-item="J2"]').click();page.locator('#modal [data-seek]').click();assert txt('#coord')=='H15'
  page.locator('[data-tool="cut"]').click();go('H16');page.keyboard.press('Enter');assert 'H16' in txt('#msg');page.locator('#undo').click();assert '已撤销' in txt('#msg')
 page.locator('#back').click();go('H16');page.screenshot(path=str(dest/'mobile-back.png'))
 pick(1);page.locator('#back').click();page.locator('[data-fault="0"]').click();page.locator('#probes [data-seek]').last.click();assert txt('#coord')=='E04'
 page.set_viewport_size({'width':1300,'height':880});page.screenshot(path=str(dest/'back-witness.png'))
 assert not errors,errors;out['browser_errors']=errors
 (dest/'results.json').write_text(json.dumps(out,ensure_ascii=False,indent=2));browser.close()
server.shutdown()
