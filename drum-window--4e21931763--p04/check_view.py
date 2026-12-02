"""Optional UI verification. Run with Playwright and Chromium on PATH."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
import json
import shutil
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

from drum import replay

root=Path(__file__).resolve().parent
out=Path(sys.argv[1])
out.mkdir(parents=True,exist_ok=True)
class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

with ThreadingHTTPServer(('127.0.0.1', 0), partial(QuietHandler, directory=root)) as server, sync_playwright() as playwright:
    Thread(target=server.serve_forever,daemon=True).start()
    browser=playwright.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1280,'height':880},device_scale_factor=1)
    errors=[]
    page.on('pageerror',lambda exc:errors.append(str(exc)))
    page.goto(f'http://127.0.0.1:{server.server_port}/demo.html')
    page.locator('#next').click()
    assert page.locator('#state').inner_text()=='等待指令 F'
    page.screenshot(path=out/'desktop.png',full_page=True)
    checks=0
    for slug in ('counterflow','fork','full'):
        page.locator('#case').select_option(slug)
        case=json.loads((root/'examples'/(slug+'.json')).read_text())
        result=json.loads((root/'evidence/summary.json').read_text())[slug]
        for strategy, layout in result['layouts'].items():
            page.locator('#strategy').select_option(strategy)
            for path, trace in case['paths'].items():
                page.locator('#path').select_option(path)
                for phase in (0,case['slots']-1):
                    page.locator('#phase').select_option(str(phase))
                    expected=replay(case,layout,trace,phase)['rows']
                    observed=page.evaluate('frames.map((f,i)=>[i,f.head,f.kind,f.symbol])')
                    assert [list(x) for x in expected]==observed,(slug,strategy,path,phase)
                    page.locator('#end').click()
                    assert page.locator('#end').is_disabled()
                    checks+=1
    page.set_viewport_size({'width':375,'height':812})
    page.locator('#case').select_option('fork')
    page.locator('#strategy').select_option('exact')
    page.locator('#phase').select_option('7')
    page.locator('#next').click()
    page.locator('#tick').focus()
    page.keyboard.press('ArrowRight')
    assert page.locator('#tick').input_value()=='2'
    assert page.evaluate('document.documentElement.scrollWidth===window.innerWidth')
    page.screenshot(path=out/'mobile.png',full_page=True)
    assert not errors,errors
    print(f'Chromium {browser.version}, {checks} traces matched Python, 375px overflow and keyboard passed')
    browser.close()
