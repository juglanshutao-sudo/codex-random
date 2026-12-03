"""Operate the V1 review reproductions at desktop and two narrow sizes."""
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
import shutil,threading,sys
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(root)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
    page=b.new_page(viewport={'width':1280,'height':900})
    page.goto(url)
    ne=page.locator('[data-action="1"]')
    print('Forecast on:',ne.get_attribute('aria-label'))
    assert '盘升可获 100 米' in ne.get_attribute('aria-label')
    assert page.get_by_role('button',name='东北滑翔，消耗 100 米。下拍预报：抵达后盘升可获 100 米').count()==1
    page.locator('#forecast').click()
    assert '预报已关闭' in ne.get_attribute('aria-label') and not page.locator('.prediction').count()
    assert '可获' not in ne.get_attribute('aria-label')
    page.reload();assert '预报已关闭' in ne.get_attribute('aria-label')
    page.locator('#forecast').click();ne.focus();page.keyboard.press('Enter')
    assert page.evaluate('document.activeElement.dataset.action')=='1'
    assert '100' in page.locator('#lift').inner_text()
    print('First move kept NE focus; actual lift:',page.locator('#lift').inner_text())
    ne.focus();page.keyboard.press('Space')
    assert page.locator('#turn').inner_text().startswith('02')
    page.locator('#help').click();page.keyboard.press('Escape')
    assert page.evaluate('document.activeElement.id')=='help'
    page.locator('#reset').click();page.locator('#confirm').click()
    assert page.evaluate('document.activeElement.id')=='reset'
    # West takes the aircraft to a border. The new nearest legal direction stays focused.
    west=page.locator('[data-action="5"]')
    west.focus();page.keyboard.press('Enter')
    fallback=page.evaluate('document.activeElement.dataset.action')
    assert fallback in ('0','4')
    for _ in range(5):page.locator('#circle').click()
    page.locator('#map .gridkey').first.focus();page.keyboard.press('Enter')
    assert page.locator('#status').inner_text()=='迫降' and page.evaluate('document.activeElement.id')=='circle'
    print('Border fallback',fallback,'; terminal focus circle; help and reset dialog openers restored.')
    for width,height in [(320,640),(390,844)]:
        m=b.new_context(viewport={'width':width,'height':height},is_mobile=True,has_touch=True)
        tab=m.new_page();tab.goto(url)
        move=tab.locator('[data-action="1"]')
        bbox=move.bounding_box()
        assert bbox['width']>=30 and tab.locator('#maphint').is_visible()
        assert tab.locator('#circle').evaluate("e=>e.classList.contains('quiet')")
        assert tab.evaluate('document.documentElement.scrollWidth<=innerWidth')
        if '--checks-only' not in sys.argv:tab.screenshot(path=root/'evidence'/f'v2-start-{width}.png')
        move.tap();tab.locator('#circle').tap()
        assert tab.locator('#turn').inner_text().startswith('02')
        print(width,'viewport; NE hit target',round(bbox['width'],1),'px; touch glide/orbit OK')
        m.close()
    b.close()
server.shutdown();server.server_close()
