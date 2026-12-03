"""Exercise the offline entry point, image export, paper sizes, replay and narrow layout."""
import argparse, hashlib, io, json, threading
from functools import partial
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from pathlib import Path
import fitz
from PIL import Image,ImageDraw
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('out',type=Path);opt=p.parse_args();out=opt.out;out.mkdir(exist_ok=True,parents=True)
if any(out.iterdir()):p.error('choose an empty output directory')
facts={}
for name,count,size in [('reader-a5',8,(148,210)),('booklet-a4',4,(297,210))]:
 d=fitz.open(ROOT/'print'/f'{name}.pdf');assert len(d)==count
 assert all(all(abs(a*25.4/72-b)<.01 for a,b in zip((pg.rect.width,pg.rect.height),size)) for pg in d)
 facts[name]={'pages':count,'mm':size}
 if name=='reader-a5':
  grid=Image.new('RGB',(840,596),'#f3efe4')
  for i,pg in enumerate(d):
   pix=pg.get_pixmap(matrix=fitz.Matrix(.5,.5));im=Image.frombytes('RGB',(pix.width,pix.height),pix.samples);grid.paste(im,((i%4)*210,(i//4)*298))
  grid.save(out/'print-contact.jpg',quality=92)
 else:
  sides=[]
  for pg in d:
   left=pg.get_text(clip=fitz.Rect(0,0,pg.rect.width*.5,pg.rect.height));right=pg.get_text(clip=fitz.Rect(pg.rect.width*.5,0,pg.rect.width,pg.rect.height));sides.append([left.splitlines()[0],right.splitlines()[0]])
  facts['sheet_sides']=sides
  pix=d[0].get_pixmap(matrix=fitz.Matrix(.85,.85));Image.frombytes('RGB',(pix.width,pix.height),pix.samples).save(out/'outside-sheet.jpg',quality=90)
server=ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=str(ROOT)))
threading.Thread(target=server.serve_forever,daemon=True).start();url='http://127.0.0.1:'+str(server.server_port)+'/index.html'
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
 ctx=b.new_context(viewport={'width':1280,'height':820},locale='zh-CN');pg=ctx.new_page();errors=[];pg.on('pageerror',lambda e:errors.append(str(e)))
 pg.goto(url);pg.locator('#plate').evaluate('(e)=>e.decode()');pg.screenshot(path=out/'desktop.jpg',type='jpeg',quality=86,full_page=True)
 names=[]
 for i in range(6):
  pg.locator('#thumbs button').nth(i).click();names.append(pg.locator('#name').inner_text());pg.locator('#reveal').click();assert '-wet.webp' in pg.locator('#plate').get_attribute('src');pg.locator('#reveal').click();assert '-print.webp' in pg.locator('#plate').get_attribute('src')
 pg.keyboard.press('ArrowRight');assert pg.locator('#name').inner_text()==names[0]
 facts['read_in_order']=names
 pg.locator('#tryTab').click();assert pg.locator('#act').is_disabled();pg.locator('#sheet').focus()
 for k in ['Space','ArrowLeft','ArrowLeft','ArrowUp','ArrowUp','Space','ArrowDown','ArrowDown','ArrowDown','ArrowDown','Space']:pg.keyboard.press(k)
 assert '3 / 3' in pg.locator('#count').inner_text();pg.locator('#angle').fill('9');pg.locator('#force').fill('68');pg.locator('#act').click();assert '02' in pg.locator('#workState').inner_text();pg.locator('#act').click()
 fingerprint=lambda:pg.locator('#sheet').evaluate("e=>e.toDataURL()")
 first=hashlib.sha256(fingerprint().encode()).hexdigest()
 with pg.expect_download() as dl:pg.locator('#recipe').click()
 recipe=dl.value;recipe.save_as(out/'specimen.json')
 with pg.expect_download() as dl:pg.locator('#png').click()
 dl.value.save_as(out/'specimen.png');assert Image.open(out/'specimen.png').size==(1200,990)
 pg.reload();pg.locator('#tryTab').click();assert hashlib.sha256(fingerprint().encode()).hexdigest()==first
 pg.locator('#reset').click();pg.locator('#load').set_input_files(out/'specimen.json');assert '恢复' in pg.locator('#notice').inner_text();assert hashlib.sha256(fingerprint().encode()).hexdigest()==first
 pg.locator('#load').set_input_files({'name':'broken.json','mimeType':'application/json','buffer':b'{}'});assert '无法读取' in pg.locator('#notice').inner_text()
 pg.screenshot(path=out/'workbench.jpg',type='jpeg',quality=84)
 m=b.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,device_scale_factor=1);mob=m.new_page();mob.goto(url);mob.locator('#plate').evaluate('(e)=>e.decode()');mob.screenshot(path=out/'mobile.jpg',type='jpeg',quality=88,full_page=True)
 assert mob.evaluate('document.documentElement.scrollWidth<=innerWidth');mob.locator('#tryTab').tap();c=mob.locator('#sheet');rect=c.bounding_box()
 for x,y in [(.34,.39),(.28,.52),(.39,.59)]:mob.touchscreen.tap(rect['x']+rect['width']*x,rect['y']+rect['height']*y)
 assert '3 / 3' in mob.locator('#count').inner_text();mob.locator('#act').tap();mob.locator('#act').tap();assert '03' in mob.locator('#workState').inner_text();assert not errors
 facts.update({'sample_bitmap_sha256':first,'reload_and_import_equal':True,'keyboard_and_touch':True,'invalid_recipe':'rejected','errors':errors});b.close()
(out/'results.json').write_text(json.dumps(facts,ensure_ascii=False,indent=2))
