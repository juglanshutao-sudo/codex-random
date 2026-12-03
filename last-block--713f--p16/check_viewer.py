"""Exercise the local edition in Chromium and leave reviewable desktop/mobile images."""
import json, threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright

def main():
    root=Path(__file__).resolve().parent
    errors=[]
    class Quiet(SimpleHTTPRequestHandler):
        def log_message(self,*args): pass
    with ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(root))) as server, sync_playwright() as p:
        threading.Thread(target=server.serve_forever,daemon=True).start()
        url=f'http://127.0.0.1:{server.server_port}/index.html'
        browser=p.chromium.launch(executable_path='/usr/bin/chromium',
                                  args=['--no-sandbox','--disable-dev-shm-usage'])
        page=browser.new_page(viewport={'width':1260,'height':900},device_scale_factor=1)
        page.on('pageerror',lambda err:errors.append(str(err)))
        page.goto(url,wait_until='load')
        for key in ['proof-04','proof-01']:
            assert page.locator(f'img[src$="{key}.jpg"]').first.evaluate('(el)=>el.complete&&el.naturalWidth>0')
        page.screenshot(path=str(root/'evidence/desktop.jpg'),type='jpeg',quality=85)
        page.get_by_role('button',name='在试印上定位这一格').click()
        sample=page.locator('#pick').inner_text()
        assert '(396, 265)' in sample and '稻黄 → 陶红 → 夜墨' in sample
        assert page.locator('[data-s="4"]').get_attribute('aria-pressed')=='true'
        page.get_by_role('button',name='镜像版面').click()
        assert '(1411, 265)' in page.locator('#pick').inner_text()
        page.locator('#proofbox').focus()
        page.keyboard.press('Shift+ArrowRight')
        assert '(1421, 265)' in page.locator('#pick').inner_text()
        page.locator('[data-s="2"]').click()
        assert page.locator('#cut').get_attribute('href')=='output/cut-02.svg'
        assert page.locator('#proof').get_attribute('src')=='output/block-02.jpg'
        page.locator('#press').scroll_into_view_if_needed()
        page.locator('#press').screenshot(path=str(root/'evidence/stage.jpg'),type='jpeg',quality=85)
        mobile=browser.new_page(viewport={'width':390,'height':844},device_scale_factor=1)
        mobile.goto(url,wait_until='load')
        assert mobile.evaluate('document.documentElement.scrollWidth<=innerWidth')
        mobile.locator('nav a[href="#press"]').click()
        mobile.locator('[data-s="3"]').click()
        mobile.locator('#proofbox').click(position={'x':80,'y':90})
        assert '纸面' in mobile.locator('#pick').inner_text()
        mobile.screenshot(path=str(root/'evidence/mobile.jpg'),type='jpeg',quality=88)
        print(json.dumps(dict(browser=browser.version,desktop='1260x900',mobile='390x844',sample=sample,
                              mirrored_keyboard_x=1421,cut_link='cut-02.svg',horizontal_overflow=False,
                              page_errors=errors),ensure_ascii=False,indent=2))
        browser.close()
    assert not errors
if __name__=='__main__':main()
