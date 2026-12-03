from playwright.sync_api import sync_playwright
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from threading import Thread
from functools import partial
import pathlib,json,sys
root=pathlib.Path(sys.argv[1]);srv=ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=str(root)))
Thread(target=srv.serve_forever,daemon=True).start()
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 p=b.new_page(viewport={'width':390,'height':844},accept_downloads=True)
 p.goto('http://127.0.0.1:'+str(srv.server_port)+'/index.html')
 p.locator('#compare').click()
 print('comparison plates',p.locator('#field svg').count())
 recipe={'format':'night-pounce/1','moth':'luna','spacing':1.273,'spread':.423,'dx':.04,'dy':0,'seed':99}
 p.locator('#import').set_input_files({'name':'sample.json','mimeType':'application/json','buffer':json.dumps(recipe).encode()})
 p.wait_for_function("document.getElementById('status').textContent.includes('已读入') || document.getElementById('status').textContent.includes('失败')")
 print('status/visible step/label',p.locator('#status').inner_text(),p.locator('#spacing').input_value(),p.locator('#v-spacing').inner_text())
 with p.expect_download() as result:p.locator('[data-export=recipe]').click()
 print('saved spacing',json.loads(pathlib.Path(result.value.path()).read_bytes())['spacing'])
 b.close()
