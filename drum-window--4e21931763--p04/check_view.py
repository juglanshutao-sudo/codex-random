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
    mixture_checks=0
    for slug in ('counterflow','fork','full','balanced'):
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
        page.locator('#path').select_option(next(iter(case['paths'])))
        page.locator('#phase').select_option('0')
        for p in range(11):
            page.locator('#mix').fill(str(p))
            row=result['mix_scan'][p]
            data=page.locator('#mixtures tr').all_text_contents()
            assert len(data)==5
            for i,(key,pure) in enumerate([*result['path_waits'].items(),('refit',row['waits'])]):
                cells=page.locator('#mixtures tr').nth(i).locator('td').all_text_contents()
                total=p*pure[0]+(10-p)*pure[1]
                worst=max(v-base for v,base in zip(pure,result['minimax']['pure_floors']))
                assert list(map(int,cells[1:]))==[total,total-row['floor'],worst]
            page.locator('#mixtures button').last.click()
            assert page.locator('#strategy').input_value()=='refit'
            expected=replay(case,row['layout'],next(iter(case['paths'].values())),0)['rows']
            observed=page.evaluate('frames.map((f,i)=>[i,f.head,f.kind,f.symbol])')
            assert observed==[list(x) for x in expected]
            mixture_checks+=1
        if slug=='balanced':
            assert '14–46' in page.locator('#note').inner_text()
        if slug=='full':
            assert '（9，8）× 317' in page.locator('#robustnote').inner_text()
    page.locator('#case').select_option('counterflow')
    page.locator('#mix').fill('1')
    page.locator('#mixtures button').nth(3).click()
    page.locator('#next').click()
    page.screenshot(path=out/'desktop.png',full_page=True)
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
    print(f'Chromium {browser.version}, {checks} traces matched Python, {mixture_checks} refitted traces, mixture tables, 375px overflow and keyboard passed')
    browser.close()
