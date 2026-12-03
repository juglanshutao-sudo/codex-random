import json,pathlib
from playwright.sync_api import sync_playwright
root=pathlib.Path.cwd()
d=next(root.glob('*1369b9aa2b--p09'))
out=root/'_lab/batches/20261202-1369b9aa2b/reviews/P09'
import http.server,threading,functools
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(http.server.SimpleHTTPRequestHandler,directory=d))
threading.Thread(target=server.serve_forever,daemon=True).start()
with sync_playwright() as p:
 browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 page=browser.new_page(viewport={'width':360,'height':740})
 page.goto('http://127.0.0.1:'+str(server.server_port)+'/index.html')
 z=lambda sel:page.locator(sel).inner_text()
 rect=page.locator('#advance').bounding_box(); print('360x740 first advance',rect);assert rect['y']+rect['height']<=740
 routes=json.loads((d/'evidence/v0-routes.json').read_text())
 stages=[]
 for i in range(3):
  page.locator('#atlas button').nth(i).click()
  for a in routes[i]['witness']:
   page.locator('#actions button').nth(a).click();page.locator('#advance').click()
  stages.append([z('#outcome'),z('#tally')])
  with page.expect_download() as dl:page.locator('#export').click()
  assert '归巢' in pathlib.Path(dl.value.path()).read_text()
  page.reload(); assert z('#turn')=='航程结束'
  page.locator('#undo').click(); assert '拍' in z('#turn')
  page.locator('#advance').click()
 page.locator('#next').click()
 for _ in range(7):page.locator('#advance').click()
 loss=z('#gatesReport');decision=z('#decision');assert '2 只偏低 1 格' in loss and '第 6 拍' in decision
 before=z('#tally');page.locator('#altTrack').click();assert '累计 8 只归巢' in z('#frameText') and z('#tally')==before
 page.locator('#scrub').press('Home');assert '起飞前' in z('#frameLabel')
 page.locator('#actualTrack').click();page.locator('#scrub').press('End');assert '累计 7 只归巢' in z('#frameText')
 page.locator('#next').click()
 for a in (0,0,0,0,0,1,0):
  page.locator('#actions button').nth(a).click();page.locator('#advance').click()
 actual=z('#tally');assert actual.lstrip().startswith('8')
 page.screenshot(path=str(out/'root-final-screen.png'),full_page=True)
 print(stages);assert all('成功' in x[0] for x in stages)
 (out/'root-final.json').write_text(json.dumps({'loss':loss,'suggestion':decision,'applied_new_route_tally':actual,'stages':stages,'advance_at_360x740':rect,'chromium_version':browser.version,'reload_undo_export':'verified all three'},ensure_ascii=False,indent=2)+'\n')
 browser.close()
