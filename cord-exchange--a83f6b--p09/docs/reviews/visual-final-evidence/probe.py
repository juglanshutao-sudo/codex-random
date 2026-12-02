from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from threading import Thread
from playwright.sync_api import sync_playwright
import json

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
s=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory='/tmp/a83f-visual-final'))
Thread(target=s.serve_forever,daemon=True).start()
with sync_playwright() as w:
  b=w.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
  p=b.new_page(viewport={'width':390,'height':844},has_touch=True,is_mobile=True)
  p.goto(f'http://127.0.0.1:{s.server_port}/cord-exchange--a83f6b--p09/')
  p.locator('#shift').select_option('1')
  for i in range(14): p.locator('#primary').tap()
  p.locator('.jack[data-port="2"]').tap()
  print('before',p.locator('#beat').inner_text(),p.locator('#cue').inner_text(),p.locator('.jack[data-port="5"]').get_attribute('aria-label'),p.locator('.cord[data-pair="1"]').inner_text())
  p.locator('.jack[data-port="5"]').tap()
  print('after',p.locator('#beat').inner_text(),p.locator('#detail').inner_text(),p.locator('.cord[data-pair="1"]').inner_text())
  assert p.locator('#beat').inner_text()=='16'
  assert p.locator('.cord small').all_text_contents()==['On hold','On hold']
  p.locator('.cord[data-pair="0"]').tap()
  p.locator('.jack[data-port="5"]').tap()
  print('busy retry',p.locator('#beat').inner_text(),p.locator('#detail').inner_text())
  assert p.locator('#beat').inner_text()=='16' and 'busy' in p.locator('#detail').inner_text()
  b.close()
s.shutdown()
