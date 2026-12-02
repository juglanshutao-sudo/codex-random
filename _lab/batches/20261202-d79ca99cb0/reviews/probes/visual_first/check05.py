import threading,subprocess,tempfile,json
from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*args): pass
s=ThreadingHTTPServer(('127.0.0.1',0),Quiet);threading.Thread(target=s.serve_forever,daemon=True).start()
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);g=b.new_page(viewport={'width':390,'height':844});g.goto(f'http://127.0.0.1:{s.server_port}/');L=g.locator
 L('[data-mode=compare]').click();assert L('#year').input_value()=='1325' and '1583' in L('#report').inner_text()
 L('[data-mode=resolve]').click();assert '1325-05-20' in L('#report').inner_text()
 L('#year').fill('1818');L('[data-mode=compare]').click();assert L('#year').input_value()=='1818' and '统一格里历日期' in L('#report').inner_text();print('comparison', L('#export-hint').inner_text())
 L('[data-mode=verify]').click()
 for key,val in [('rule','gregorian'),('feast','pentecost'),('relation','before'),('weekday','sun'),('civil','gregorian')]:L('#'+key).select_option(val)
 L('#label').fill('1818-05-03');assert '相符' in L('#report').inner_text()
 with g.expect_download() as di:L('#download').click()
 tmp=Path(tempfile.mkdtemp(prefix='paschal-final-'));f=tmp/'correct.json';di.value.save_as(f); doc=json.loads(f.read_text());assert doc['result']['date']['jdn']==2385193
 L('header a').focus();g.keyboard.press('Enter');assert L('#references').is_visible() and L('#references').evaluate('(n)=>n.open');print('references open; mobile width',g.evaluate('document.documentElement.scrollWidth'))
 for name,msg,rc in [('correct','复核一致',0),('changed','result.date.jdn',1),('broken','JSON',2)]:
  f=tmp/(name+'.json')
  if name=='changed':
   doc['result']['date']['jdn']+=1;f.write_text(json.dumps(doc))
  if name=='broken':f.write_text('{broken')
  with g.expect_file_chooser() as ch:L('#choose-record').click()
  ch.value.set_files(f);g.wait_for_function("(s)=>document.getElementById('audit-result').textContent.includes(s)",arg=msg)
  print(name,L('#audit-result').inner_text())
  run=subprocess.run(['node','cli.cjs','audit',str(f)],capture_output=True,text=True);print(run.returncode,run.stdout,run.stderr);assert run.returncode==rc
  if name=='changed':
   assert '2385194 → 2385193' in L('#audit-result').inner_text() and '2385193' in L('#report').inner_text()
   with g.expect_download() as di:L('#download').click()
   assert json.loads(Path(di.value.path()).read_text())['result']['date']['jdn']==2385193
 b.close()
