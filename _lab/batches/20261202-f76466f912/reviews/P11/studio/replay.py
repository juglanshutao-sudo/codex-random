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
 assert not errors,errors
 print('page errors',errors)
 browser.close()
