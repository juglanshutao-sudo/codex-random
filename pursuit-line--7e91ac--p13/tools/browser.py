"""Play the real game and collect desktop / small-screen evidence."""
import json
import os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
evidence = root/'evidence'
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass

def run():
    server=ThreadingHTTPServer(('127.0.0.1',0), partial(Quiet,directory=str(root)))
    Thread(target=server.serve_forever,daemon=True).start()
    url=f'http://127.0.0.1:{server.server_port}/'
    report={}
    record=json.loads((evidence/'club-run.json').read_text())
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox'])
        for name,w,h in [('desktop',1320,900),('mobile',390,844),('narrow',320,650)]:
            page=browser.new_page(viewport={'width':w,'height':h},is_mobile=name!='desktop',has_touch=name!='desktop',reduced_motion='reduce')
            errors=[]
            page.on('pageerror',lambda err: errors.append(str(err)))
            page.goto(url)
            for i,a in enumerate(record['actions']):
                page.locator('[data-pace="'+a['pace']+'"]').click()
                if a['rotate']: page.locator('#rotate').check()
                if name!='desktop': page.locator('#ride').tap()
                else: page.locator('#ride').focus(); page.keyboard.press('Enter')
                if i==5 and name!='narrow':
                    page.evaluate('window.scrollTo(0,0)')
                    page.wait_for_timeout(400)
                    page.screenshot(path=evidence/(name+'.png'),full_page=name!='desktop')
            assert page.locator('#result').inner_text()=='本队获胜'
            assert page.locator('#time').inner_text()=='4:10.894'
            page.locator('#watch').click()
            page.locator('#next').click()
            assert page.locator('#scrubval').inner_text()=='1 / 16'
            page.locator('#scrub').focus();page.keyboard.press('End')
            assert page.locator('#scrubval').inner_text()=='16 / 16'
            page.locator('#back').click()
            page.reload();page.locator('#saved').click()
            page.locator('#scrub').focus();page.keyboard.press('End')
            assert page.locator('#time').inner_text()=='4:10.894'
            page.locator('#prev').click()
            assert page.locator('#scrubval').inner_text()=='15 / 16'
            page.locator('#branch').click()
            page.locator('#tactic summary').click();page.locator('#release').check()
            page.locator('[data-pace="drive"]').click()
            assert '将退' in page.locator('#roster').inner_text()
            page.locator('#ride').click()
            assert page.locator('#time').inner_text()=='4:09.578'
            assert '快 1.316 秒' in page.locator('#comparison').inner_text()
            assert '战术退赛' in page.locator('#roster').inner_text()
            if name=='desktop':
                page.evaluate('window.scrollTo(0,0)')
                page.screenshot(path=evidence/'branch-finish.png')
            page.reload();page.locator('#saved').click()
            page.locator('#scrub').focus();page.keyboard.press('End')
            assert page.locator('#time').inner_text()=='4:09.578'
            for bad in ({**record,'course':['club']},{k:v for k,v in record.items() if k!='course'},
                        {**record,'actions':[{**record['actions'][0],'pace':['drive']},*record['actions'][1:]]}):
                page.evaluate("(r)=>localStorage.setItem('pursuit-line:last:v1',JSON.stringify(r))",bad)
                page.reload()
                assert page.locator('#saved').is_hidden()
            page.locator('#course').select_option('final');page.locator('#reset').click()
            for _ in range(9):
                page.locator('[data-pace="drive"]').click();page.locator('#ride').click()
            assert page.locator('#result').inner_text()=='未能完赛'
            assert page.locator('#time').inner_text()=='—'
            page.locator('#reset').click()
            for lap in range(1,17):
                if lap in (5,9,13,16): page.locator('#rotate').check()
                page.locator('#ride').click()
            assert page.locator('#result').inner_text()=='对手获胜'
            assert page.locator('#glabel').inner_text()=='本队落后'
            assert page.locator('#time').inner_text()=='4:08.400'
            page.locator('#watch').click()
            page.locator('#scrub').focus();page.keyboard.press('End');page.keyboard.press('ArrowLeft')
            page.locator('#branch').click()
            page.locator('#tactic summary').click();page.locator('#release').check()
            page.locator('#ride').click()
            assert page.locator('#result').inner_text()=='本队获胜'
            assert page.locator('#glabel').inner_text()=='本队领先'
            assert page.locator('#gap').inner_text()=='−0.010 s'
            assert page.evaluate('document.documentElement.scrollWidth===window.innerWidth')
            assert not errors,errors
            report[name]={'viewport':[w,h],'win':'4:10.894','replay_after_reload':True,'legacy_win_ms':250894,'branch_win_ms':249578,'branch_advantage_ms':1316,'version2_reloaded':True,'bad_records_rejected':3,'dnf_lap':9,'final_swap_gap_ms':220,'final_release_gap_ms':-10,'overflow':False,'page_errors':errors}
            page.close()
        browser.close()
    server.shutdown()
    print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':run()
