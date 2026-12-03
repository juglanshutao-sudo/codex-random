import functools,http.server,threading,sys,math,json,tempfile,pathlib,subprocess
import fitz
from playwright.sync_api import sync_playwright
root=pathlib.Path.cwd()
d=next(root.glob('*--1369b9aa2b--p08'))
out=root/'_lab/batches/20261202-1369b9aa2b/reviews/P08'
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(http.server.SimpleHTTPRequestHandler,directory=d))
threading.Thread(target=server.serve_forever,daemon=True).start()
with tempfile.TemporaryDirectory() as td,sync_playwright() as p:
 page=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']).new_page(viewport={'width':360,'height':740})
 page.goto(f'http://127.0.0.1:{server.server_port}/')
 page.locator('#offset').fill('-2');page.locator('#unit').select_option('cm');page.locator('#path').select_option('1');page.locator('#next').click()
 def state():return [page.locator('#'+k).inner_text() for k in ['current','spec','longest','budget']]
 a=state()
 page.reload();assert a==state() and a[-1]!=a[-2]
 with page.expect_download() as saved:page.locator('#export').click()
 plan=pathlib.Path(td)/'plan.json';saved.value.save_as(plan)
 doc=json.loads(plan.read_text());assert doc['offset']==-2 and doc['step']==1
 page.locator('#width').fill('0');assert page.locator('#print').is_disabled()
 page.locator('#revert').click();assert state()==a
 page.locator('#reset').click();page.locator('#upload').set_input_files(plan)
 page.wait_for_function("document.querySelector('#offset').value==='-2'");assert state()==a
 page.locator('#upload').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':b'{"version":-2}'})
 page.wait_for_function("document.querySelector('#filemsg').textContent.includes('保留')");assert state()==a
 page.locator('#reset').click()
 with page.expect_download() as saved:page.locator('#ruler').click()
 pdf=pathlib.Path(td)/'ruler.pdf';saved.value.save_as(pdf)
 assert pdf.read_bytes()==(d/'demo/satomi-ruler-a4.pdf').read_bytes()
 docpdf=fitz.open(pdf);assert len(docpdf)==2
 pages=[];pitch=math.sqrt(2)*2.25*25.4
 for ix,pag in enumerate(docpdf):
  words=pag.get_text('words'); res=[]
  for side in ['L','R']:
   points=[(w[4],w[0]*25.4/72) for w in words if w[4] in [side+str(i) for i in range(6)]]
   points=sorted(set(round(x,4) for k,x in points))
   res+=[v-u for u,v in zip(points,points[1:])]
  assert all(abs(x-pitch)<.002 for x in res)
  pages.append({'page_inches':[v/72 for v in (pag.rect.width,pag.rect.height)],'observed_target_pitch_mm':res})
 proof={'before_after_reload_and_import':a,'exported_json':doc,'page_measurements':pages,'expected_pitch_mm':pitch,'pdf_byte_match':True,'narrow_overflow':page.evaluate('document.documentElement.scrollWidth-innerWidth')}
 assert proof['narrow_overflow']==0
 (out/'root-final.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n')
 print(proof)
