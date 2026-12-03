"""Replay actual user entry points on a fresh origin and ephemeral port."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from tempfile import TemporaryDirectory
import argparse,json,shutil,wave
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass

def main(capture):
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=ROOT))
    Thread(target=server.serve_forever,daemon=True).start()
    url=f'http://127.0.0.1:{server.server_port}/index.html'
    with sync_playwright() as p, TemporaryDirectory() as scratch:
        browser=p.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
        tab=browser.new_page(viewport={'width':1280,'height':900},accept_downloads=True)
        errors=[]
        tab.on('pageerror',lambda e:errors.append(str(e)))
        tab.goto(url);tab.locator('#play').wait_for()
        assert '12 / 12' in tab.locator('#coverage').inner_text()
        if capture:
            capture.mkdir(parents=True,exist_ok=True)
            tab.screenshot(path=capture/'desktop.png')
        tab.locator('#play').click();tab.wait_for_function("document.querySelector('#play').textContent.includes('暂停')")
        tab.wait_for_timeout(300);tab.locator('#play').click();assert '继续' in tab.locator('#play').inner_text()
        tab.locator('#restart').click();tab.wait_for_function("document.querySelector('#play').textContent.includes('暂停')")
        tab.get_by_label('静音声部 1 低鼓').click()
        assert tab.get_by_label('静音声部 1 低鼓').get_attribute('aria-pressed')=='true'
        assert '暂停' in tab.locator('#play').inner_text()
        assert '可听 9 / 12' in tab.locator('#coverage').inner_text()
        for i in [1,2,3]: tab.locator('.track button').nth(i).click()
        assert '可听 0 / 12' in tab.locator('#coverage').inner_text()
        assert '暂停' in tab.locator('#play').inner_text()
        for i in [1,2,3]: tab.locator('.track button').nth(i).click()
        tab.get_by_label('声部 2 入场').select_option('4');assert '空拍 2 格 · 合击 2 格' in tab.locator('#coverage').inner_text()
        tab.locator('#bpm').fill('152');tab.locator('#bpm').press('Tab')
        tab.locator('#loops').select_option('2')
        tab.locator('#title').fill('我的移位');tab.locator('#title').press('Tab')
        files={}
        for name in ['save','audio','proof','print']:
            with tab.expect_download() as action: tab.locator('#'+name).click()
            dest=Path(scratch)/action.value.suggested_filename;action.value.save_as(dest);files[name]=dest
        data=json.loads(files['save'].read_text());cert=json.loads(files['proof'].read_text())
        assert data['phases']==[0,4,6,9] and data['muted'][0] and not cert['exact']
        with wave.open(str(files['audio'])) as sound:
            assert (sound.getframerate(),sound.getnchannels(),sound.getnframes())==(24000,2,round(24000*30/152*12*2))
        assert '我的移位' in files['print'].read_text()
        tab.locator('#locked').select_option('0')
        tab.locator('#findRepair').click()
        assert '最少移动 1 个声部' in tab.locator('#repairResult').inner_text()
        if capture: tab.screenshot(path=capture/'desktop-repair.png',full_page=True)
        tab.locator('#applyRepair').click()
        assert tab.get_by_label('声部 2 入场').input_value()=='3'
        assert tab.get_by_label('静音声部 1 低鼓').get_attribute('aria-pressed')=='true'
        tab.locator('#piece').select_option('1')
        assert '3 组入场' in tab.locator('#result').inner_text() and '2 类' in tab.locator('#result').inner_text()
        tab.locator('#motif').fill('0,1,4');tab.locator('#motifForm button').click()
        assert '无解' in tab.locator('#result').inner_text()
        tab.locator('#file').set_input_files(files['save']);tab.wait_for_function("document.querySelector('#scoreTitle').textContent==='我的移位'")
        tab.reload();assert tab.locator('#scoreTitle').inner_text()=='我的移位'
        tab.locator('#file').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':b'{}'})
        tab.wait_for_function("document.querySelector('#status').textContent.includes('无法打开')")
        assert tab.locator('#scoreTitle').inner_text()=='我的移位'
        mobile=browser.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True)
        mobile.goto(url);mobile.locator('#play').wait_for()
        assert mobile.evaluate('document.documentElement.scrollWidth <= innerWidth')
        if capture: mobile.screenshot(path=capture/'mobile.png')
        mobile.locator('.gridscroll').evaluate('(e)=>e.scrollLeft=e.scrollWidth')
        mobile.locator('.beat').last.click();assert '格 11' in mobile.locator('#readout').inner_text()
        mobile.get_by_label('声部 2 入场').select_option('4')
        mobile.locator('#findRepair').click()
        assert '最少移动 1 个声部' in mobile.locator('#repairResult').inner_text()
        if capture: mobile.screenshot(path=capture/'mobile-repair.png',full_page=True)
        mobile.locator('#applyRepair').click()
        assert '12 / 12' in mobile.locator('#coverage').inner_text()
        assert not errors,errors
        print(json.dumps({'chromium':browser.version,'flows':['play','pause','restart','mute','shift with collision','tempo','loop count','WAV/SVG/project/certificate download','multi-class','no solution','import','reload','invalid import atomicity','mobile last beat'],'widths':[1280,390],'pageErrors':errors},ensure_ascii=False))
        browser.close()
    server.shutdown();server.server_close()

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--capture',type=Path);main(parser.parse_args().capture)
