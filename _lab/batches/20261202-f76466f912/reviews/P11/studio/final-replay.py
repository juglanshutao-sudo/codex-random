"""Usage: python interaction.py PROJECT_DIR; offline browser loads files from that directory."""
from pathlib import Path
import json,sys,tempfile,math,xml.etree.ElementTree as ET
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright
root=Path(sys.argv[1]).resolve()
with sync_playwright() as p:
 browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 ctx=browser.new_context(viewport={'width':390,'height':844},accept_downloads=True,is_mobile=True,has_touch=True)
 def route(r):
  f=root/(urlsplit(r.request.url).path.lstrip('/') or 'index.html')
  if f.is_file():
   mime={'html':'text/html','mjs':'text/javascript','css':'text/css'}.get(f.suffix[1:],'text/plain')
   r.fulfill(body=f.read_bytes(),content_type=mime+'; charset=utf-8')
  else: r.fulfill(status=404,body='')
 ctx.route('http://test.local/**',route)
 page=ctx.new_page(); errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 page.goto('http://test.local/')
 base=json.loads((root/'examples/scene.axis.json').read_text())
 x=base['shots'][0]; x.update(a={'x':40,'y':30},b={'x':60,'y':30},c={'x':50,'y':31},lens=32,aim='both',note='午后 & 雨',title='近轴见证')
 base['shots']=[x];base['title']='近轴实拍'
 page.locator('#file').set_input_files({'name':'neutral.json','mimeType':'application/json','buffer':json.dumps(base).encode()})
 page.get_by_text('近轴实拍',exact=True).wait_for()
 print('near-axis:',page.locator('#cutTitle').inner_text(),page.locator('#detail').inner_text(),page.locator('#order').inner_text())
 page.locator('#rename').tap();page.locator('#renameInput').fill('已保存');page.locator('button[value=ok]').tap()
 page.get_by_text('已保存',exact=True).wait_for();page.locator('#rename').tap()
 page.locator('#renameInput').fill('应取消');page.keyboard.press('Escape')
 page.wait_for_timeout(120)
 print('rename after Escape:',page.locator('#sceneTitle').inner_text())
 with page.expect_download() as dl: page.locator('#export').tap()
 paper=ctx.new_page();paper.set_content(dl.value.path().read_text())
 print('paper:',paper.locator('article').inner_text().splitlines())
 data=json.loads(paper.locator('#axis-project').text_content())
 assert data['shots']==base['shots'];paper.close()
 with page.expect_download() as dl: page.locator('#save').tap()
 assert json.loads(dl.value.path().read_text())==data
 page.reload(); page.get_by_text(data['title'],exact=True).wait_for()

 assert '头部中心在画外' in page.locator('#order').inner_text()
 assert '接近重合' not in page.locator('#detail').inner_text()
 assert '右手为＋侧' in page.locator('.axis-key').inner_text()
 import copy
 first=copy.deepcopy(x);second=copy.deepcopy(x)
 first.update(id='before',title='斜轴旧机位',a={'x':30,'y':20},b={'x':55,'y':39},c={'x':70,'y':12})
 second.update(id='after',title='斜轴新机位',a=first['a'],b=first['b'],c={'x':31,'y':60})
 d=dict(base,title='斜轴复验',shots=[first,second])
 def load(d):
  page.locator('#file').set_input_files({'name':'test.axis.json','mimeType':'application/json','buffer':json.dumps(d).encode()})
  page.get_by_text(d['title'],exact=True).wait_for()
 load(d)
 page.locator('[data-shot="1"]').tap()
 assert page.locator('#cutTitle').inner_text()=='机位过轴'
 page.locator('#compare summary').tap()
 page.locator('#pairFrames figure').first.wait_for()
 assert page.locator('#pairFrames figure').count()==2
 page.locator('#bridge').tap()
 assert page.locator('.shot').count()==3
 assert page.locator('#cutTitle').inner_text()=='轴上机位'
 page.locator('[data-shot="2"]').tap()
 assert page.locator('#cutTitle').inner_text()=='轴上后重建'
 with page.expect_download() as dl: page.locator('#export').tap()
 html=dl.value.path().read_text();paper=ctx.new_page();paper.set_content(html)
 assert paper.locator('article').count()==3
 printed=paper.locator('article').nth(1).inner_text()
 assert '朝向镜头' in printed and '背向镜头' in printed
 roundtrip=json.loads(paper.locator('#axis-project').text_content());bridge=roundtrip['shots'][1]
 assert roundtrip['shots'][0]==first and roundtrip['shots'][2]==second
 A,B,C=(bridge[k] for k in ('a','b','c'))
 cross=(B['x']-A['x'])*(C['y']-A['y'])-(B['y']-A['y'])*(C['x']-A['x'])
 assert abs(cross)<1e-10 and bridge['seconds']==2
 page.locator('#file').set_input_files({'name':'export.storyboard.html','mimeType':'text/html','buffer':html.encode()})
 page.wait_for_function("document.querySelectorAll('.shot').length===3 && document.querySelector('#cutTitle').textContent==='起始镜头'")
 print('diagonal bridge',C,'cross product',cross,'length',bridge['seconds'],'s; both original shots retained; printed and imported three shots')
 blocked=dict(d,title='边缘演员',shots=[dict(first),dict(second,a={'x':0,'y':0},b={'x':100,'y':64})])
 load(blocked); page.locator('[data-shot="1"]').tap()
 if not page.locator('#compare').get_attribute('open')=='': page.locator('#compare summary').tap()
 page.locator('#bridge').tap();msg=page.locator('#message').inner_text()
 assert len(page.locator('.shot').all())==2 and '不足 0.8 米' in msg
 print('no-room rejection:',msg)
 assert not errors,errors
 print('page errors',errors)
 browser.close()
