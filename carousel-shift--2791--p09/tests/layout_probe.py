"""Black-box measurement on any served version, including the frozen V1 tree."""
import argparse
import json
import shutil
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright

parser=argparse.ArgumentParser()
parser.add_argument('directory',nargs='?',default=str(Path(__file__).resolve().parents[1]))
args=parser.parse_args()
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=args.directory))
threading.Thread(target=server.serve_forever,daemon=True).start()
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=shutil.which('chromium') or None,args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':375,'height':812},is_mobile=True,has_touch=True,device_scale_factor=1)
    page.goto('http://127.0.0.1:'+str(server.server_port))
    page.locator('#chapter').select_option('5')
    page.locator('#board text').first.wait_for()
    print(json.dumps(page.evaluate("""() => {
      const glyph = s => {
        const t = Array.from(document.querySelectorAll('#board text')).find(e=>e.textContent===s);
        return Math.round(parseFloat(getComputedStyle(t).fontSize)*t.getScreenCTM().a*10)/10;
      };
      const rect = q=>document.querySelector(q).getBoundingClientRect();
      const a=rect('.controls'), b=rect('#schedule');
      return {viewport:[innerWidth,innerHeight], stationFontCssPx:glyph('01'),bagFontCssPx:glyph('A'),
        buttonsAndBridgeBothVisible:a.bottom<=innerHeight&&b.bottom<=innerHeight,
        verticalGapCssPx:Math.round(Math.max(b.top-a.bottom, a.top-b.bottom,0)),
        horizontalOverflow:document.documentElement.scrollWidth-innerWidth};
    }"""),ensure_ascii=False))
    browser.close()
server.shutdown()
