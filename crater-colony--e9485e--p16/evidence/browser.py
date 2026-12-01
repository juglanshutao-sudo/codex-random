"""Exercise gameplay in Chromium on desktop and a touch viewport; optional captures."""
from pathlib import Path
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
import argparse,json,shutil
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
def run(out):
    if out:out.mkdir(parents=True,exist_ok=True)
    class Silent(SimpleHTTPRequestHandler):
        def log_message(self,*args): pass
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(Silent,directory=ROOT))
    Thread(target=server.serve_forever,daemon=True).start()
    try:
        with sync_playwright() as w:
            browser=w.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
            for name,width,height in [('desktop',1280,880),('mobile',390,844)]:
                p=browser.new_page(viewport={'width':width,'height':height},has_touch=name=='mobile')
                errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
                p.goto(f'http://127.0.0.1:{server.server_port}/')
                def press(selector):
                    el=p.locator(selector)
                    if name=='mobile':el.tap()
                    else:el.click()
                press('[data-i="25"]')
                assert p.locator('.clone').count() and p.locator('.jump').count()
                if out:p.screenshot(path=out/(name+'.png'))
                press('[data-i="11"]')
                p.wait_for_function("document.getElementById('ply').textContent==='已走 2 手'")
                assert p.locator('#entries li').count()==2
                s=p.locator('#entries').inner_text()
                assert 'E1、F2' in s and 'C7' in s
                assert p.locator('.flip-marker.a').count()==2 and p.locator('.flip-marker.b').count()==1
                assert p.locator('#flipKey').is_visible()
                if out:p.screenshot(path=out/(name+'-reply.png'))
                p.reload();p.wait_for_function("document.getElementById('ply').textContent==='已走 2 手'")
                press('#files')
                with p.expect_download() as download:press('#download')
                record=json.loads(Path(download.value.path()).read_bytes())
                assert len(record['moves'])==2
                p.locator('#file').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':b'{"format":"bad"}'})
                p.wait_for_function("document.getElementById('problem').textContent.includes('未载入')")
                press('#close');press('#review');assert p.locator('#slider').input_value()=='0'
                saved_before=p.evaluate("localStorage.getItem('crater-colony-game-v1')")
                press('#trial');p.locator('#trialMove').select_option('25,31')
                assert p.locator('#actualScore').inner_text()=='5 ∶ 2' and p.locator('#testScore').inner_text()=='6 ∶ 2'
                press('#answered')
                assert p.locator('#actualScore').inner_text()=='4 ∶ 3' and p.locator('#testScore').inner_text()=='3 ∶ 5'
                assert 'C4、E4、D5' in p.locator('#trialDesc').inner_text()
                assert p.locator('#trialBoard .difference').count()>0
                if out:p.screenshot(path=out/(name+'-trial.png'))
                p.locator('#trialMove').select_option('25,11')
                assert p.locator('#trialBoard .difference').count()==0
                press('#close')
                assert p.locator('#slider').input_value()=='0'
                press('#files')
                with p.expect_download() as after_trial:press('#download')
                archive=Path(after_trial.value.path()).read_bytes()
                assert archive==Path(download.value.path()).read_bytes()
                assert p.evaluate("localStorage.getItem('crater-colony-game-v1')")==saved_before
                print(name,'counterfactual 6-2 to 3-5; archive byte-identical; replay cursor 0',flush=True)
                press('#close')
                press('#next');assert 'E4' in p.locator('#hint').inner_text()
                press('#live');press('#new')
                p.locator('#map').select_option('basin');p.locator('#seed').fill('24');press('#start')
                while '获胜' not in p.locator('#phase').inner_text() and p.locator('#phase').inner_text()!='平局':
                    path=p.evaluate("""()=>{const s=history.states.at(-1);return s.side==='A'?legal(s.board,'A')[0]:null}""")
                    if path:
                        press(f'[data-i="{path[0]}"]');press(f'[data-i="{path[1]}"]')
                    p.wait_for_function("history.states.at(-1).reason || history.states.at(-1).side==='A'")
                print(name,'reply',s.replace(chr(10),' '),'finish',p.locator('#hint').inner_text(),flush=True)
                press('#files');p.locator('#file').set_input_files({'name':'saved.json','mimeType':'application/json','buffer':json.dumps(record).encode()})
                p.wait_for_function("document.getElementById('ply').textContent==='已走 2 手'")
                assert p.locator('#entries').inner_text()==s
                press('#files');p.locator('#file').set_input_files(str(ROOT/'samples/vesper-24.json'))
                p.wait_for_function("document.getElementById('phase').textContent==='琥珀获胜'")
                p.reload();press('#review')
                assert p.locator('#board button[tabindex="0"]').count()==1
                p.locator('#board button[tabindex="0"]').focus();p.keyboard.press('ArrowRight')
                assert p.locator('#board button:focus').get_attribute('data-i')=='1'
                print(name,'extinction import + refresh + replay keyboard A1 to B1',flush=True)
                assert p.evaluate('document.documentElement.scrollWidth<=innerWidth') and not errors,errors
                p.close()
            browser.close()
    finally:server.shutdown();server.server_close()
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--out',type=Path);run(parser.parse_args().out)
