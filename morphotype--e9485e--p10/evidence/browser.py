"""Run actual desktop and touchscreen workflow. Requires Playwright and Chromium."""
from pathlib import Path
import argparse
import json
import shutil
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    server=ThreadingHTTPServer(("127.0.0.1",0),partial(SimpleHTTPRequestHandler,directory=str(ROOT)))
    Thread(target=server.serve_forever,daemon=True).start()
    with sync_playwright() as w:
        browser=w.chromium.launch(executable_path=shutil.which("chromium"),args=["--no-sandbox"])
        for name,sz in [('desktop',(1360,900)),('mobile',(390,844))]:
            page=browser.new_page(viewport={'width':sz[0],'height':sz[1]},has_touch=name=='mobile',accept_downloads=True)
            errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
            page.goto(f'http://127.0.0.1:{server.server_port}/');page.wait_for_selector('#samples button')
            page.wait_for_function("document.getElementById('age').textContent==='680'")
            page.screenshot(path=str(args.out/f'{name}.png'),full_page=True)
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
            page.get_by_role('button',name='Barrier').click()
            canvas=page.locator('#print')
            if name=='mobile': canvas.tap(position={'x':110,'y':80})
            else:
                canvas.focus();canvas.press('ArrowRight');canvas.press('Space')
            with page.expect_download() as d:page.locator('#save').click()
            dest=args.out/f'{name}-field.json';d.value.save_as(dest)
            saved=json.loads(dest.read_text());assert sum(saved['wall'])>0
            page.locator('#step').click();assert page.locator('#age').inner_text()=='681'
            page.locator('#file').set_input_files(str(dest));page.get_by_role('button',name='Replace field').click()
            page.wait_for_function("document.getElementById('age').textContent==='680'")
            with page.expect_download() as d:page.locator('#save').click()
            assert json.loads(Path(d.value.path()).read_bytes())==saved
            page.reload();page.wait_for_function("document.getElementById('age').textContent==='680'")
            page.locator('#file').set_input_files(str(dest))
            page.wait_for_function("document.getElementById('message').textContent.startsWith('Field opened')")
            page.locator('#run').click();page.wait_for_function('field.age>680')
            page.locator('#run').click();age=page.locator('#age').inner_text();page.wait_for_timeout(170)
            assert page.locator('#age').inner_text()==age
            with page.expect_download() as d:page.locator('#export').click()
            d.value.save_as(args.out/f'{name}-edited.png')
            if name=='mobile':
                page.locator('.choose').tap()
                page.get_by_role('button',name='Glacial drift').tap()
                page.get_by_role('button',name='Replace field').tap()
                page.wait_for_function("document.getElementById('title').textContent==='Glacial drift'")
                assert canvas.bounding_box()['y']<175
                page.locator('#seed').fill('-1');page.locator('#restart').tap()
                assert page.locator('#seed').get_attribute('aria-invalid')=='true'
                assert page.locator('#seederror').inner_text()
                page.locator('#seed').fill('100');page.locator('#restart').tap()
                assert canvas.bounding_box()['y']<175
                print('mobile select and regrow canvas y:',canvas.bounding_box()['y'],'seed:',page.locator('#seed').input_value())
            # A multi-event stroke and subsequent model evolution must rewind as a unit.
            with page.expect_download() as d:page.locator('#save').click()
            baseline=Path(d.value.path()).read_bytes()
            for paint_tool in ['Reagent','Barrier','Eraser']:
                page.get_by_role('button',name=paint_tool,exact=True).click()
                if name=='desktop':
                    area=canvas.bounding_box()
                    page.mouse.move(area['x']+85,area['y']+90);page.mouse.down()
                    page.mouse.move(area['x']+115,area['y']+103,steps=6);page.mouse.up()
                else:canvas.tap(position={'x':90,'y':90})
                page.locator('#step').click();page.locator('#feed').press('ArrowRight')
                page.locator('#rewind').click()
                with page.expect_download() as d:page.locator('#save').click()
                assert Path(d.value.path()).read_bytes()==baseline
                assert page.locator('#rewind').is_disabled()
            print(name,'three tools rewind complete field + rate + step; downloaded JSON byte-identical')
            assert not errors,errors
            print(name,'wall cells',sum(saved['wall']),'reopened identical; paused',age,'PNG exported')
            page.close()
        browser.close()
    server.shutdown();server.server_close()
if __name__=='__main__': main()
