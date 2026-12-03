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
 br.close()
srv.shutdown()
