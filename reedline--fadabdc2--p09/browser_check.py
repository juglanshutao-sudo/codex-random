"""Exercise desktop and mobile Chromium through public controls; optional evidence output."""
import argparse
import json
import shutil
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parent
def run(output=None):
    reports={}
    def shot(page,name):
        if output: page.screenshot(path=output/(name+'.png'), full_page=True)
    def tap(page,point):
        page.locator('[data-point="'+point+'"]').click()
    def check_width(page):
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    class QuietFiles(SimpleHTTPRequestHandler):
        def log_message(self,*args): pass
    with ThreadingHTTPServer(('127.0.0.1',0),partial(QuietFiles,directory=str(ROOT))) as server, sync_playwright() as pw:
        threading.Thread(target=server.serve_forever,daemon=True).start()
        url='http://127.0.0.1:'+str(server.server_port)+'/index.html'
        browser=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
        desktop=browser.new_page(viewport={'width':1280,'height':900},reduced_motion='reduce')
        errors=[]
        desktop.on('pageerror',lambda err: errors.append(str(err)))
        desktop.goto(url);check_width(desktop)
        shot(desktop,'desktop')
        desktop.get_by_role('button',name='Playing rules').click()
        assert desktop.locator('dialog').is_visible()
        desktop.keyboard.press('Escape');assert not desktop.locator('dialog').is_visible()
        desktop.locator('[data-point=d3]').focus()
        desktop.keyboard.press('ArrowRight')
        assert desktop.locator('[data-point=e3]').evaluate('el => el === document.activeElement')
        desktop.keyboard.press('Enter')
        assert desktop.locator('.move-choice').count()==2
        shot(desktop,'capture-choice')
        desktop.get_by_role('button',name='Approach · 2 stones').click()
        tap(desktop,'d4');tap(desktop,'e5')
        assert desktop.locator('#action-title').inner_text()=='Study solved'
        desktop.locator('#prev').click();assert desktop.locator('#basalt').inner_text()=='02'
        desktop.locator('#live').click();assert desktop.locator('#basalt').inner_text()=='00'
        desktop.get_by_label('Board selection').select_option('full')
        shot(desktop,'full-board')
        assert desktop.locator('#ivory').inner_text()==desktop.locator('#basalt').inner_text()=='22'
        # Greedy learner: first legal source, first available destination and first capture;
        # complete every optional relay. Basalt uses the actual in-game opponent.
        interactions=0
        for _ in range(500):
            desktop.wait_for_function("document.querySelector('#turn').textContent !== 'Basalt to move'")
            if desktop.locator('#turn').text_content()=='Finished': break
            if desktop.locator('.move-choice').count(): desktop.locator('.move-choice').first.click()
            elif desktop.locator('#points .target').count(): desktop.locator('#points .target').first.click()
            else: desktop.locator('#points .allowed').first.click()
            interactions+=1
        else: raise AssertionError('game exceeded action limit')
        end=desktop.locator('#action-title').inner_text()
        assert end in ('Ivory wins','Basalt wins','Draw by repetition','Draw after 80 quiet turns')
        transcript=[desktop.locator('#logline').inner_text()]
        while desktop.locator('#prev').is_enabled():
            desktop.locator('#prev').click()
            transcript.append(desktop.locator('#logline').inner_text())
        transcript.reverse()
        assert any(x.startswith('Basalt') for x in transcript)
        reports['desktop']={'viewport':[1280,900],'originalStudy':'cleared, reviewed, restored','fullGame':end,
                            'humanClicks':interactions,'ledger':transcript}
        mobile=browser.new_page(viewport={'width':390,'height':844},device_scale_factor=1,is_mobile=True,has_touch=True)
        mobile.on('pageerror',lambda err: errors.append(str(err)))
        mobile.goto(url)
        mobile.get_by_label('Board selection').select_option('crossing')
        check_width(mobile)
        assert mobile.locator('#edition').bounding_box()['width'] >= 130
        shot(mobile,'mobile')
        mobile.locator('[data-point=e3]').tap()
        mobile.get_by_role('button',name='Withdraw · 1 stone').tap()
        for p in ('f4','f5','g5','g4'): mobile.locator('[data-point='+p+']').tap()
        assert mobile.locator('#action-title').inner_text()=='Study solved'
        mobile.locator('#reset').tap();mobile.locator('[data-point=e3]').tap()
        mobile.locator('.move-choice').last.tap();mobile.locator('#stop').tap()
        assert mobile.locator('#action-title').inner_text()=='Study incomplete'
        reports['mobile']={'viewport':[390,844],'fiveStepStudy':'cleared via touch','voluntaryStop':'incomplete','horizontalOverflow':False}
        browser.close()
        server.shutdown()
        assert not errors, errors
        reports['uncaughtPageErrors']=errors
    if output: (output/'browser-run.json').write_text(json.dumps(reports,indent=2)+'\n')
    print('Chromium desktop and touch passed:',end,'in',len(transcript)-1,'individual steps;',interactions,'human clicks.')
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--capture',action='store_true',help='replace screenshots and transcript in evidence/')
    run(ROOT/'evidence' if parser.parse_args().capture else None)
