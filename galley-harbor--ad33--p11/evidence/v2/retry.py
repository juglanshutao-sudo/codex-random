"""Operate the real player then simulate the left WAV arriving after the first request."""
import json
from pathlib import Path
import subprocess
import sys
from playwright.sync_api import sync_playwright

HERE=Path(__file__).resolve().parent
P=HERE.parents[1]
def snap(page):
    return {'state':page.locator('#status').inner_text(),'mode':page.locator('#modeTitle').inner_text(),'position':float(page.locator('#seek').input_value()),'selection':page.locator('[data-mode][aria-pressed=true]').inner_text(),'width':page.evaluate('document.documentElement.scrollWidth')}
def cue(page,index):
    page.locator('#cues button').nth(index).click()
    page.wait_for_function("document.querySelector('#status').textContent === '播放中'")
def switch(page,name):
    page.locator(f'[data-mode={name}]').click()
server=subprocess.Popen([sys.executable,'-B',str(P/'src/serve.py')],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True)
try:
    url=server.stdout.readline().strip()
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
        page=browser.new_page(viewport={'width':360,'height':740})
        page.goto(url)
        normal=[snap(page)]
        switch(page,'harbor');cue(page,0);page.wait_for_timeout(370);normal.append(snap(page))
        switch(page,'galley');page.wait_for_timeout(430);normal.append(snap(page))
        page.locator('#toggle').click();normal.append(snap(page))
        cue(page,5);page.wait_for_timeout(560);normal.append(snap(page))
        switch(page,'mono');page.wait_for_timeout(80);normal.append(snap(page))
        page.locator('summary').click()
        normal.append({'score_rows':page.locator('#rows tr').count(),'score_visible':page.locator('.notes').get_attribute('open') is not None})
        page.screenshot(path=str(HERE/'mobile.png'),full_page=True)
        page.close()
        missing=browser.new_page()
        attempts=[]
        def away(route):
            attempts.append(route.request.url)
            if len(attempts)==1: route.fulfill(status=404,body='temporary missing')
            else: route.continue_()
        missing.route('**/audio/harbor.wav',away)
        missing.goto(url)
        switch(missing,'harbor')
        missing.wait_for_function("document.querySelector('#status').textContent.includes('未能载入')")
        failed=snap(missing)
        response=missing.request.get(url.replace('index.html','audio/harbor.wav'),headers={'Range':'bytes=0-43'})
        missing.locator('#toggle').click()
        missing.wait_for_function("document.querySelector('#status').textContent === '播放中'")
        missing.wait_for_timeout(450)
        retried=snap(missing)
        assert retried['position'] > 0 and len(attempts) > 1
        attempts_before_reload=len(attempts)
        missing.reload();switch(missing,'harbor');cue(missing,1);missing.wait_for_timeout(350)
        reloaded=snap(missing)
        browser.close()
    print(json.dumps({'browser_version':subprocess.check_output(['chromium','--version'],text=True).strip(),'normal':normal,'error':{'before':failed,'restored_HTTP_range':response.status,'after_retry_without_reload':retried,'requests_before_reload':attempts_before_reload,'after_reload':reloaded}},ensure_ascii=False,indent=2))
finally:
    server.terminate()
    server.wait()
