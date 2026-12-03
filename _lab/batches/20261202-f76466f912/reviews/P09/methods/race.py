from playwright.sync_api import sync_playwright
from pathlib import Path
import mimetypes
import sys
root=Path(sys.argv[1]).resolve()
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
 print('Chromium',browser.version, flush=True)
 page=browser.new_page()
 page.route('http://harbour.test/**', lambda r: r.fulfill(path=root/(r.request.url.split('harbour.test/',1)[1] or 'index.html')))
 page.goto('http://harbour.test/')
 page.wait_for_selector('.cell')
 page.locator('[data-mode=cpu]').click()
 def cell(name):
  page.locator('[data-n="'+str(6*(int(name[1])-1)+ord(name[0])-65)+'"]').click()
 def move(a,b):
  cell(a);cell(b);page.locator('#commit').click()
 move('A5','A4')
 page.wait_for_function("document.getElementById('stepCount').textContent==='2 手'")
 move('A4','A3');page.locator('#agree').click()
 print('dialog opened:',page.locator('#confirm').is_visible(),page.locator('#score').inner_text(),page.locator('#stepCount').inner_text(),flush=True)
 page.wait_for_timeout(620)
 print('620 ms later:',page.locator('#confirm').is_visible(),page.locator('#score').inner_text(),page.locator('#stepCount').inner_text(),flush=True)
 page.locator('#yes').click()
 print('accepted result:',page.locator('#route').inner_text(),flush=True)
 browser.close()
