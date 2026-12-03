"""Retry original 404 on the same page, then exercise forward/reverse listening and first-reveal exports."""
import json
from pathlib import Path
import subprocess
import sys
from playwright.sync_api import sync_playwright
h=Path(__file__).resolve().parent;p=h.parents[4]/'galley-harbor--ad33--p11'
server=subprocess.Popen([sys.executable,'-B',p/'src/serve.py'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True)
results={}
try:
    url=server.stdout.readline().strip()
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
        pg=b.new_page(viewport={'width':360,'height':700});attempts=[]
        def lost(route):
            attempts.append(1)
            route.fulfill(status=404,body='gone') if len(attempts)==1 else route.continue_()
        pg.route('**/audio/harbor.wav',lost)
        pg.goto(url);pg.locator('[data-mode=harbor]').click()
        pg.wait_for_function("document.querySelector('#status').textContent.includes('未能载入')")
        restored=pg.request.get(url.replace('index.html','audio/harbor.wav'),headers={'Range':'bytes=0-43'})
        pg.locator('#toggle').click()
        pg.wait_for_function("Number(document.querySelector('#seek').value)>.15")
        results['retry']={'attempts':len(attempts),'media_http':restored.status,'ui':pg.locator('#status').inner_text(),'seconds':pg.locator('#seek').input_value(),'no_page_reload':True}
        assert len(attempts)>=2 and results['retry']['ui']=='播放中'
        original=b.new_page()
        original_attempts=[]
        def missing_first(route):
            original_attempts.append(1)
            if len(original_attempts)==1:route.fulfill(status=404,body='temporary')
            else:route.continue_()
        original.route('**/audio/harbor.wav',missing_first)
        original.goto(url);original.locator('[data-mode=harbor]').click()
        original.wait_for_function("document.querySelector('#status').textContent.includes('未能载入')")
        original.locator('[data-mode=galley]').click()
        original.locator('#cues button').nth(1).click()
        original.wait_for_function("Number(document.querySelector('#seek').value)>41.6")
        original.locator('[data-mode=harbor]').click()
        original.wait_for_function("Number(document.querySelector('#seek').value)>42")
        results['original_switch_back']={'attempts':len(original_attempts),'seconds':original.locator('#seek').input_value(),'mode':original.locator('#modeTitle').inner_text(),'state':original.locator('#status').inner_text()}
        assert results['original_switch_back']['state']=='播放中' and '左轨' in results['original_switch_back']['mode']
        original.close()
        for order in ('ab','ba'):
            clip_requests=[]
            pg=b.new_page(viewport={'width':320,'height':730})
            pg.on('request',lambda req:clip_requests.append(req.url.split('/audio/windows/')[-1]) if '/audio/windows/' in req.url else None)
            pg.goto(url.replace('index.html','listen.html?order='+order+'&cue=6'))
            before=pg.locator('body').inner_text()
            assert all(t not in before for t in ['靠岸铃','两只碗','饭上桌'])
            assert not pg.locator('#playDry').is_visible() and pg.evaluate('document.documentElement.scrollWidth')==320
            for track in ('A','B'):
                pg.locator('#play'+track).click()
                pg.wait_for_function("document.querySelector('#status').textContent.startsWith('播放中')")
                pg.wait_for_function("!document.querySelector('#time').textContent.startsWith('0.0')")
                pg.locator('#stop').click()
            pg.locator('#noteA').fill('代理验表/揭晓前记录')
            pg.locator('#reveal').click();pg.locator('#playDry').click()
            pg.wait_for_function("document.querySelector('#status').textContent.startsWith('播放中')")
            answer=pg.locator('#answer').inner_text()
            pg.locator('#noteA').fill('代理验表/揭晓后记录')
            with pg.expect_download() as event:pg.locator('#save').click()
            report=json.loads(Path(event.value.path()).read_text())
            last=report['records'][5]
            assert last['before_any_reveal']['A']=='代理验表/揭晓前记录' and last['A']=='代理验表/揭晓后记录'
            ordered=list(dict.fromkeys(clip_requests))
            assert ordered==(['06/one.flac','06/two.flac','06/dry.flac'] if order=='ab' else ['06/two.flac','06/one.flac','06/dry.flac'])
            results[order]={'requests':ordered,'answer':answer,'expanded_before':False,'before_reveal':last['before_any_reveal'],'after_reveal':last['A'],'actual_plays':last['plays'],'first_reveal':report['first_reveal']}
            pg.close()
        b.close()
    print(json.dumps(results,indent=2,ensure_ascii=False))
finally:
    server.terminate();server.wait()
