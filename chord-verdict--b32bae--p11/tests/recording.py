"""Drive scoped capture with Chromium key events and check exports against pinned QMK."""
import json, os, sys, tempfile, threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'oracle'))
from reference import build,run

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass

def exported(page,path):
    with page.expect_download(timeout=5000) as download: page.locator('#save').click()
    download.value.save_as(path)
    return json.loads(path.read_text())

def fresh(browser):
    page=browser.new_page(viewport={'width':1350,'height':900},accept_downloads=True)
    page.goto('http://127.0.0.1:48111/')
    return page

def run_checks(browser,tmp):
    output={}
    for modifier in ('Control','Meta','Alt','Shift'):
        for modifier_first_up in (False,True):
            page=fresh(browser)
            page.locator('#record').click()
            page.keyboard.down('j')
            page.keyboard.down(modifier)
            if modifier_first_up:
                page.keyboard.up(modifier)
                page.keyboard.up('j')
            else:
                page.keyboard.up('j')
                page.keyboard.up(modifier)
            page.keyboard.press('k')
            page.locator('#record').click()
            p=tmp/'roundtrip.json'
            data=exported(page,p)
            edges=[(x['key'],x['edge']) for x in data['session']['events']]
            expected=[('J','down'),('J','up'),('K','down'),('K','up')]
            assert edges==expected,(modifier,modifier_first_up,edges,data['output'])
            assert all(x['kind']=='key' for x in data['output'])
            assert data['output']==run(tmp,data['session'])
            page.locator('#file').set_input_files(p)
            assert exported(page,p)['output']==data['output']
            output[modifier+('_released_first' if modifier_first_up else '_held_through_release')]=data['session']
            page.context.close()
    for modifier in ('Control','Meta','Alt'):
        page=fresh(browser)
        page.locator('#record').click()
        page.keyboard.down(modifier);page.keyboard.down('j');page.keyboard.up(modifier)
        page.keyboard.up('j');page.keyboard.press('k')
        page.locator('#record').click()
        data=exported(page,tmp/'shortcut.json')
        assert [(x['key'],x['edge']) for x in data['session']['events']]==[('K','down'),('K','up')]
        assert data['output']==run(tmp,data['session'])
        output['skip_'+modifier+'_shortcut']=data['session']
        page.context.close()
    page=fresh(browser)
    page.locator('#record').click();page.keyboard.down('j')
    page.locator('h1').click();page.keyboard.up('j')
    data=exported(page,tmp/'blur.json')
    assert len(data['session']['events'])==1 and data['session']['events'][0]['edge']=='down'
    assert data['output']==run(tmp,data['session'])
    output['blur_while_held']=data['session']
    # Key identity survives Shift changing "1" to "!" before keyup.
    page.locator('#record').click();page.keyboard.down('Digit1');page.keyboard.down('Shift')
    page.keyboard.up('Digit1');page.keyboard.up('Shift');page.locator('#record').click()
    data=exported(page,tmp/'shift.json')
    assert [(x['key'],x['edge']) for x in data['session']['events']]==[('1','down'),('1','up')]
    assert data['output']==run(tmp,data['session'])
    output['shift_number_release']=data['session']
    return output

if __name__=='__main__':
    server=ThreadingHTTPServer(('127.0.0.1',48111),partial(Quiet,directory=str(ROOT)))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    with tempfile.TemporaryDirectory() as d,sync_playwright() as p:
        tmp=Path(d);build(tmp)
        b=p.chromium.launch(executable_path=os.getenv('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox'])
        cases=run_checks(b,tmp)
        print(json.dumps({'browser':b.version,'cases':cases},indent=2))
        b.close()
