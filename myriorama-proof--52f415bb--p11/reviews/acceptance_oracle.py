from playwright.sync_api import sync_playwright
from pathlib import Path
from functools import partial
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from threading import Thread
import json,csv,sys,math,fitz
root=Path.cwd();work=Path(sys.argv[1]);work.mkdir(parents=True,exist_ok=True)
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--disable-crashpad-for-testing','--no-sandbox'])
 p=b.new_page(viewport={'width':1280,'height':900}); errors=[]
 p.on('pageerror',lambda e:errors.append(str(e)))
 html=(root/'index.html').read_text().replace('<link rel="stylesheet" href="style.css">','<style>'+(root/'style.css').read_text()+'</style>')
 for n in ('model.js','artwork.js','app.js'):html=html.replace('<script src="'+n+'"></script>','<script>'+(root/n).read_text()+'</script>')
 p.set_content(html);p.click('#worst')
 print('entry',b.version,p.inner_text('#summary'))
 p.locator('[data-index="2"]').click();p.select_option('#feature','shore');p.fill('#ri','37');p.click('#edit button.primary');print('repair',p.inner_text('#summary'))
 def download(sel,name):
  with p.expect_download() as dl:p.click(sel)
  dl.value.save_as(work/name)
 download('#save','fixed.json');download('#csv','fixed.csv')
 assert sum(1 for r in csv.DictReader((work/'fixed.csv').open()) if r['status']=='pass')==90
 d=json.loads((work/'fixed.json').read_text());d['cards']=d['cards']*2
 p.set_input_files('#file',dict(name='twelve.json',mimeType='application/json',buffer=json.dumps(d).encode()));p.wait_for_function("document.querySelectorAll('.card').length===12")
 p.evaluate('window.print=()=>{}');p.click('#print');p.pdf(path=work/'twelve.pdf',prefer_css_page_size=True,print_background=True)
 p.locator('details').last.click();p.click('#blank');p.pdf(path=work/'blank.pdf',prefer_css_page_size=True,print_background=True)
 for filename in ('twelve.pdf','blank.pdf'):
  doc=fitz.open(work/filename);assert len(doc)==2
  counts=[];dims=[]
  for page in doc:
   assert abs(page.rect.width*25.4/72-210)<1 and abs(page.rect.height*25.4/72-297)<1
   crops=[q for q in page.get_drawings() if len(q['items'])==8 and q['type']=='s' and .4<q['width']<.51];counts.append(len(crops))
   for q in crops:
    xp=[a.x for _,a,b in q['items'] if abs(a.x-b.x)<.001];yp=[a.y for _,a,b in q['items'] if abs(a.y-b.y)<.001]
    dims.append(((max(xp)-min(xp))*25.4/72,(max(yp)-min(yp))*25.4/72))
  assert counts==[6,6] and all(abs(w-50)<.02 and abs(h-72)<.02 for w,h in dims)
  print(filename,'pages/crops',len(doc),counts,'mm',dims[0])
 d['cards']=d['cards'][:4];d['cut']=.8
 for i,c in enumerate(d['cards']):
  for j,l in enumerate(d['layers']):
   v=c['lines'][l['key']];v.update(rs=(i-.3*j)/3,ls=(2*j-i)/4)
 p.set_input_files('#file',dict(name='slope.json',mimeType='application/json',buffer=json.dumps(d).encode()));p.wait_for_function("document.querySelectorAll('.card').length===4")
 download('#csv','slopes.csv');rows=list(csv.DictReader((work/'slopes.csv').open()))
 for row in rows:
  a=d['cards'][int(row['left_index'])-1]['lines'][row['layer']];bb=d['cards'][int(row['right_index'])-1]['lines'][row['layer']]
  gap=abs(a['right']-bb['left'])+d['cut']*(abs(a['rs'])+abs(bb['ls']))
  angle=abs(math.degrees(math.atan(a['rs'])-math.atan(bb['ls'])))
  assert abs(gap-float(row['worst_mm']))<1e-12 and abs(angle-float(row['angle_deg']))<1e-12
 print('independent slope rows',len(rows))
 p.set_viewport_size(dict(width=390,height=844));p.evaluate('window.scrollTo(0,0)');p.screenshot(path=work/'mobile-review.png')
 print('mobile width',p.evaluate('document.documentElement.scrollWidth'),p.evaluate('innerWidth'))
 # One card appears again as the existing left card after add. Its own left edge is 5 mm below the reference.
 d['cards']=d['cards'][:1];d['cards'][0]['lines']['shore']['left']=42
 for v in d['cards'][0]['lines'].values():v.update(ls=0,rs=0)
 p.set_input_files('#file',dict(name='one.json',mimeType='application/json',buffer=json.dumps(d).encode()));p.wait_for_function("document.querySelectorAll('.card').length===1")
 p.click('#add');print('add selector',p.locator('#pA').input_value(),p.locator('#pB').input_value(),'measures',p.inner_text('#result').replace('\n',' | '))
 # Legal blank boundary y=h for middle layer.
 d['layers'][1]['base']=d['height']
 p.set_input_files('#file',dict(name='edge.json',mimeType='application/json',buffer=json.dumps(d).encode()));p.wait_for_function("document.querySelectorAll('.card').length===1")
 p.click('#add');download('#save','legal-edge.json');e=json.loads((work/'legal-edge.json').read_text());print('new card mid vs height',e['cards'][-1]['lines']['shore']['mid'],e['height'])
 p.set_input_files('#file',work/'legal-edge.json');p.wait_for_timeout(300);print('reopen',p.inner_text('#status'))
 print('page errors',errors);b.close()
