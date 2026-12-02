import sys, json, threading, functools
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(sys.argv[1]).resolve()
out=Path(__file__).parent
rounds=[(5,2,'guessB','A',0,0),(3,3,'guessB','A',0,4),(1,6,'bank','B',4,10),(4,4,'guessA','B',4,10),(6,1,'bank','A',7,12),(2,5,'bank','B',7,17)]
with sync_playwright() as p:
 browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 page=browser.new_page(viewport={'width':390,'height':900},accept_downloads=True)
 page.on('dialog',lambda d:d.accept())
 server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(SimpleHTTPRequestHandler,directory=root))
 threading.Thread(target=server.serve_forever,daemon=True).start()
 page.goto(f'http://127.0.0.1:{server.server_port}/index.html')
 page.locator('summary').click(); page.locator('#order').fill('426135');page.locator('#useOrder').click()
 page.locator('#startSeal').select_option('A')
 previews=['426','261','613','135','35','5']
 for n, (a,b,action,win,scorea,scoreb) in enumerate(rounds):
  assert ''.join(page.locator('#gallery .value').all_text_contents())==previews[n]
  assert page.locator('#reveal').is_disabled()
  page.locator(f'#A{a}').click()
  assert page.locator('#reveal').is_disabled()
  page.locator(f'#B{b}').click();page.locator('#reveal').click()
  assert page.locator('#phase').inner_text().startswith(win)
  print('round',n+1,page.locator('#guide').inner_text(),end=' ')
  if n==5: assert page.locator('#guessA').count()==0
  page.locator('#'+action).click()
  assert (int(page.locator('#sa').inner_text()),int(page.locator('#sb').inner_text()))==(scorea,scoreb)
  print(page.locator('#seal').inner_text(),page.locator('#rack').inner_text(),scorea,scoreb)
  if n==1: page.reload();assert page.locator('#rows p').count()==2
 assert page.locator('#phase').inner_text().startswith('B')
 with page.expect_download() as download: page.locator('#save').click()
 saved=out/'game.json';download.value.save_as(saved)
 page.locator('#undo').click();assert page.locator('#rows p').count()==5
 page.locator('#import').set_input_files(saved);page.wait_for_function("document.querySelector('#rows').childElementCount===6")
 assert page.locator('#sb').inner_text()=='17'
 page.locator('#again').click();assert 'B' in page.locator('#seal').inner_text()
 assert ''.join(page.locator('#gallery .value').all_text_contents())=='426'
 print('reload, undo, export, import, same-order with exchanged seal passed')
 browser.close()
