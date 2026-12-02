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
        def download_record():
            with desktop.expect_download() as capture:
                desktop.get_by_role('button',name='Save record').click()
            return json.loads(Path(capture.value.path()).read_text())
        def upload_record(data):
            with desktop.expect_file_chooser() as chooser:
                desktop.get_by_role('button',name='Open record').click()
            chooser.value.set_files({'name':'test.json','mimeType':'application/json',
                                    'buffer':json.dumps(data).encode()})
        def visible_board():
            return desktop.locator('#points button').evaluate_all(
                "nodes => nodes.map(n=>n.querySelector('.dark')?'B':n.querySelector('.light')?'I':'.').join('')")
        desktop.get_by_role('button',name='Playing rules').click()
        assert desktop.locator('dialog').is_visible()
        desktop.keyboard.press('Escape');assert not desktop.locator('dialog').is_visible()
        desktop.keyboard.press('Tab');desktop.keyboard.press('Tab')
        assert desktop.evaluate('document.activeElement.dataset.point')=='d3'
        desktop.keyboard.press('ArrowRight')
        assert desktop.locator('[data-point=e3]').evaluate('el => el === document.activeElement')
        desktop.keyboard.press('Enter')
        assert desktop.locator('.move-choice').count()==2
        shot(desktop,'capture-choice')
        def threats():
            return desktop.locator('#points .threat').evaluate_all('nodes => nodes.map(n => n.dataset.point)')
        assert threats()==['f3','g3'], threats()
        desktop.keyboard.press('Tab')
        assert threats()==['c3'], threats()
        desktop.keyboard.press('Shift+Tab')
        desktop.keyboard.press('Enter')
        assert desktop.evaluate('document.activeElement.dataset.point')=='e3'
        for key in ('ArrowLeft','ArrowUp','Enter','ArrowRight','ArrowUp','Enter'):
            desktop.keyboard.press(key)
        assert desktop.evaluate('document.activeElement.id')=='action-title'
        assert desktop.locator('#action-title').inner_text()=='Study solved'
        desktop.locator('#prev').click();assert desktop.locator('#basalt').inner_text()=='02'
        desktop.locator('#live').click();assert desktop.locator('#basalt').inner_text()=='00'
        desktop.get_by_label('Board selection').select_option('crossing')
        desktop.locator('#edition').focus()
        desktop.keyboard.press('Tab')
        for key in ('ArrowRight','Space','Tab','Enter'):
            desktop.keyboard.press(key)
        assert desktop.evaluate('document.activeElement.dataset.point')=='e3'
        for keys in [('ArrowRight','ArrowUp'),('ArrowUp',),('ArrowRight',),('ArrowDown',)]:
            for key in keys: desktop.keyboard.press(key)
            desktop.keyboard.press('Enter')
        assert desktop.locator('#action-title').inner_text()=='Study solved'
        assert desktop.evaluate('document.activeElement.id')=='action-title'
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
        full_record=download_record()
        if output: (output/'full-game.reedline.json').write_text(json.dumps(full_record,indent=2)+'\n')
        final_board=visible_board()
        transcript=[desktop.locator('#logline').inner_text()]
        while desktop.locator('#prev').is_enabled():
            desktop.locator('#prev').click()
            transcript.append(desktop.locator('#logline').inner_text())
        transcript.reverse()
        assert any(x.startswith('Basalt') for x in transcript)
        desktop.get_by_label('Board selection').select_option('fork')
        tap(desktop,'e3');desktop.locator('.move-choice').first.click()
        live_board=visible_board()
        partial_record=download_record()
        assert partial_record['turns']==[{'steps':['d3-e3A'],'complete':False}]
        upload_record(full_record)
        desktop.get_by_text('Verified 29 steps.').wait_for()
        assert desktop.locator('#stepcount').inner_text()=='Step 0 / 29'
        for expected in transcript[1:]:
            desktop.locator('#next').click()
            assert desktop.locator('#logline').inner_text()==expected
        assert visible_board()==final_board and desktop.locator('#action-title').inner_text()==end
        forged=json.loads(json.dumps(full_record))
        forged['turns'][0]['steps'][0]='a1-a2P'
        upload_record(forged)
        desktop.get_by_text('Could not open record.',exact=False).wait_for()
        assert visible_board()==final_board
        desktop.locator('#live').click()
        assert visible_board()==live_board and desktop.locator('#stop').is_visible()
        desktop.locator('#reset').click()
        desktop.reload()
        upload_record(partial_record);desktop.get_by_text('Verified 1 step.').wait_for()
        desktop.locator('#next').click()
        assert visible_board()==live_board and desktop.locator('#action-title').inner_text()=='Unfinished record'
        desktop.locator('#timeline').focus()
        desktop.keyboard.press('Home')
        assert desktop.locator('#stepcount').inner_text()=='Step 0 / 1'
        desktop.keyboard.press('End')
        assert visible_board()==live_board
        reports['scorebook']={'reopenedSteps':len(transcript)-1,'result':end,'tamperedMove':'rejected','midRelay':'round trip preserved','liveGame':'restored after review'}
        reports['desktop']={'viewport':[1280,900],'originalStudy':'cleared, reviewed, restored','fullGame':end,
                            'humanClicks':interactions,'ledger':transcript,'keyboardStudies':['The fork: Approach, focus E3, three-step clear','Crosscurrent: Withdraw, focus E3, five-step clear']}
        mobile=browser.new_page(viewport={'width':390,'height':844},device_scale_factor=1,is_mobile=True,has_touch=True)
        mobile.on('pageerror',lambda err: errors.append(str(err)))
        mobile.goto(url)
        mobile.get_by_label('Board selection').select_option('crossing')
        check_width(mobile)
        assert mobile.locator('#edition').bounding_box()['width'] >= 130
        shot(mobile,'mobile')
        mobile.set_viewport_size({'width':360,'height':640})
        mobile.locator('[data-point=e3]').tap()
        boxes=[mobile.locator(s).bounding_box() for s in ('#board','.move-choice:first-child','.move-choice:last-child')]
        assert all(b['y']>=0 and b['y']+b['height']<=640 for b in boxes), boxes
        if output: mobile.screenshot(path=output/'mobile-choice-360.png')
        mobile.get_by_role('button',name='Withdraw · 1 stone').tap()
        for p in ('f4','f5','g5','g4'): mobile.locator('[data-point='+p+']').tap()
        assert mobile.locator('#action-title').inner_text()=='Study solved'
        mobile.locator('#reset').tap();mobile.locator('[data-point=e3]').tap()
        mobile.locator('.move-choice').last.tap();mobile.locator('#stop').tap()
        assert mobile.locator('#action-title').inner_text()=='Study incomplete'
        reports['mobile']={'viewport':[390,844],'fiveStepStudy':'cleared via touch','voluntaryStop':'incomplete','horizontalOverflow':False,'decisionViewport':[360,640],'boardAndDecisionBounds':boxes}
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
