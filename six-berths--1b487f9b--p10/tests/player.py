from pathlib import Path
import sys, os
from functools import partial
from threading import Thread
from http.server import ThreadingHTTPServer
from playwright.sync_api import sync_playwright
p=Path(__file__).resolve().parents[1];sys.path.insert(0,str(p))
from listen import AlbumHandler
srv=ThreadingHTTPServer(('127.0.0.1',0),partial(AlbumHandler,directory=p))
Thread(target=srv.serve_forever,daemon=True).start()
with sync_playwright() as pw:
 br=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 d=br.new_page(viewport={'width':1280,'height':850});d.goto(f'http://127.0.0.1:{srv.server_port}')
 d.wait_for_function("document.querySelector('audio').readyState>=2")
 for m,t in enumerate([14.4,32,39.6]):
  d.locator('[data-ch]').nth(m).click();d.locator('#point').click()
  d.wait_for_function(f"Math.abs(document.querySelector('audio').currentTime-{t})<.02")
  for v in [1,0]:
   d.locator('[data-ver]').nth(v).click()
   d.wait_for_function(f"document.querySelector('audio').readyState>=2&&Math.abs(document.querySelector('audio').currentTime-{t})<.02")
  print('paused A/B',m+1,t)
 d.locator('[data-ch="0"]').click();d.locator('#point').click();d.locator('#play').click()
 d.wait_for_function("document.querySelector('audio').currentTime>14.55")
 d.evaluate("for(const v of [1,0,1,0,1])document.querySelector('[data-ver=\"'+v+'\"]').click()")
 d.wait_for_function("document.querySelector('audio').currentTime>14.65&&!document.querySelector('audio').paused&&document.querySelector('audio').currentSrc.endsWith('open-tongues.wav')")
 print('burst A/B continuous',d.locator('audio').evaluate('a=>a.currentTime'))
 d.locator('#play').click();d.locator('#point').click()
 print('repeat position',d.locator('audio').evaluate('a=>a.currentTime'))
 assert d.locator('#contact-key').is_hidden()
 d.locator('[data-ver="0"]').click();d.wait_for_function("document.querySelector('audio').readyState>=2 && !waiting")
 d.locator('[data-ch="0"]').click()
 if path:=os.environ.get('CAPTURE_DIR'):
  target=Path(path);target.mkdir(parents=True,exist_ok=True)
  d.screenshot(path=target/'desktop.png',full_page=True)
  d.set_viewport_size({'width':390,'height':844});d.screenshot(path=target/'mobile.png',full_page=True)
  assert d.evaluate("document.documentElement.scrollWidth===innerWidth")
 for i,a,b in [(0,32,33.2),(1,32.4,34.2)]:
  d.locator('[data-phrase]').nth(i).click()
  d.wait_for_function(f"document.querySelector('audio').currentTime>={a}&&!document.querySelector('audio').paused")
  d.locator('[data-ver="1"]').click()
  d.wait_for_function("!waiting && !document.querySelector('audio').paused")
  assert d.locator('#meter polyline').count()==2
  assert d.locator('#meter-ver').inner_text().startswith("无压音对照")
  d.wait_for_function(f"document.querySelector('audio').paused && Math.abs(document.querySelector('audio').currentTime-{b})<.02")
  d.locator('#play').click()
  d.wait_for_function(f"document.querySelector('audio').currentTime>{a}+.03&&document.querySelector('audio').currentTime<{a}+.65")
  d.locator('[data-ver="0"]').click()
  d.wait_for_function(f"!waiting&&document.querySelector('audio').currentTime>{a}+.08")
  d.locator('#play').click()
  if path and i==1:d.screenshot(path=target/'study.png',full_page=True)
  print('excerpt',i+1,a,b,'A/B, stop and replay OK')
 d.locator('#whole').click()
 assert d.locator('#detail').is_hidden()
 d.wait_for_function("!document.querySelector('audio').paused")
 br.close()
srv.shutdown()
