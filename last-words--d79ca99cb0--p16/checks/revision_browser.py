from pathlib import Path
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from threading import Thread
from playwright.sync_api import sync_playwright
import sys
base=Path.cwd()
server=ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=base))
Thread(target=server.serve_forever,daemon=True).start()
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 page=b.new_page(viewport=dict(width=420,height=900))
 page.goto(f'http://127.0.0.1:{server.server_port}/')
 page.locator('#new').click()
 page.locator('#namefield').fill('Three shores')
 page.locator('#inputsource').fill('北|sea|月|rise')
 page.locator('#mode').select_option('marks')
 page.locator('#apply').click()
 for i,x in enumerate(['初雪向','from the','灯照','we all']):page.locator('.body').nth(i).fill(x)
 page.locator('#source').click()
 page.locator('#inputsource').fill('sea|北|sea|月|rise')
 assert '4 retained, 1 new' in page.locator('#formhint').inner_text()
 page.screenshot(path=str(base/'evidence/v2-revision.png'))
 page.locator('#apply').click()
 def bodies():return page.locator('.body').evaluate_all('(nodes)=>nodes.map(x=>x.value)')
 assert bodies()==['','初雪向','from the','灯照','we all']
 page.reload()
 assert bodies()==['','初雪向','from the','灯照','we all']
 page.locator('#source').click()
 page.locator('#inputsource').fill('月|rise')
 assert '初雪向' in page.locator('#formhint').inner_text()
 page.locator('#apply').click()
 assert bodies()==['灯照','we all']
 page.locator('#undo').click()
 assert bodies()==['','初雪向','from the','灯照','we all']
 print(b.version,'insertion, displaced-opening preview, source shrink, reload and undo passed')
 b.close()
server.shutdown()
