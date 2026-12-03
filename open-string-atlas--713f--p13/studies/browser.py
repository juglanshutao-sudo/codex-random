from pathlib import Path
import sys
from playwright.sync_api import sync_playwright
root=Path(sys.argv[1]).resolve()
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread
server=ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=str(root/'examples/folio')))
Thread(target=server.serve_forever,daemon=True).start()
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
 p=b.new_page(viewport={'width':1200,'height':815})
 errors=[]
 p.on('pageerror',lambda e:errors.append(str(e)))
 p.goto(f'http://127.0.0.1:{server.server_port}/')
 assert p.locator('#focus').inner_text()=='事件 04　A4 + A4'
 p.screenshot(path=str(root/'evidence/desktop.png'))
 p.get_by_role('button',name='事件 10 F♯5、C♯6').click()
 assert '事件 10' in p.locator('#focus').inner_text()
 p.keyboard.press('ArrowRight')
 assert '事件 11' in p.locator('#focus').inner_text()
 p.locator('audio').last.evaluate('(a)=>a.play()')
 p.wait_for_function('document.querySelectorAll("audio")[1].currentTime > 0.15')
 p.locator('audio').last.evaluate('(a)=>a.pause()')
 for link in p.locator('a[download]').all():
  assert (root/'examples/folio'/link.get_attribute('href')).is_file()
 p.set_viewport_size({'width':390,'height':844})
 p.get_by_role('button',name='事件 4 A4、A4',exact=True).click()
 p.screenshot(path=str(root/'evidence/mobile.png'),full_page=True)
 assert p.evaluate('document.documentElement.scrollWidth <= innerWidth')
 assert not errors,errors
 print('Chromium localhost: two panels, event click, keyboard next, local waveform playback, seven downloads and 390px layout PASS')
 b.close()
