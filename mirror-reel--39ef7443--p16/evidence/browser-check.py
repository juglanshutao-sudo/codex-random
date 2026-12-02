from pathlib import Path
from playwright.sync_api import sync_playwright
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
import shutil
import tempfile
p=Path(__file__).resolve().parent.parent;dest=p/'evidence';log=[]
server=ThreadingHTTPServer(("127.0.0.1",0),partial(SimpleHTTPRequestHandler,directory=p))
Thread(target=server.serve_forever,daemon=True).start()
base="http://127.0.0.1:"+str(server.server_port)+"/"
with sync_playwright() as api:
 b=api.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox','--disable-dev-shm-usage'])
 page=b.new_page(viewport={'width':1280,'height':900},device_scale_factor=1,accept_downloads=True)
 page.on('pageerror',lambda err:log.append(str(err)))
 page.goto(base+'index.html');page.wait_for_function('scenery && cells.length===12')
 page.screenshot(path=dest/'desktop.png',full_page=True)
 page.locator('#next').click(); assert page.locator('#cell').inner_text()=='02'
 page.locator('#play').click();page.wait_for_timeout(440);page.locator('#play').click();assert float(page.locator('#angle').input_value())>30
 page.locator('#eye').focus();page.keyboard.press('ArrowRight');assert page.locator('#eyeValue').inner_text()=='1°'
 page.locator('#count').select_option('8');page.wait_for_function('cells.length===8')
 page.locator('#subject').select_option('marks');page.wait_for_timeout(200)
 page.locator('#diameter').select_option('160');page.locator('#frames button').nth(7).click();assert page.locator('#cell').inner_text()=='08'
 page.locator('#next').click();assert page.locator('#cell').inner_text()=='01'
 with page.expect_download() as dl: page.locator('#download').click()
 assert dl.value.suggested_filename=='mirror-reel-marks-8x-160mm.svg'
 with tempfile.TemporaryDirectory() as directory:
  exported=Path(directory)/'print.svg';dl.value.save_as(exported)
  assert '160 mm' in exported.read_text() and '502.655 mm' in exported.read_text()
 page.locator('#scene').select_option('plain');page.wait_for_timeout(100);page.screenshot(path=dest/'calibration.png',full_page=True)
 page.set_viewport_size({'width':390,'height':844});page.emulate_media(reduced_motion='reduce')
 page.reload();page.wait_for_function('scenery && cells.length===12')
 assert page.evaluate('document.documentElement.scrollWidth===innerWidth')
 assert page.locator('#play').inner_text()=='▶ 放映'
 page.screenshot(path=dest/'mobile.png',full_page=True)
 page.goto(base+'evidence/print-120mm.svg');page.set_viewport_size({'width':1130,'height':800});page.screenshot(path=dest/'print-preview.png')
 b.close()
 assert not log,log
 print('Chromium loopback HTTP: 1280×900 and 390×844. Passed step, play/pause, keyboard, observer, 8-facet wrap, backdrop, calibration, A4 download and mobile overflow. No page errors.')
