"""Exercise the browser's normal entry points and capture the evidence."""
import argparse
import functools
import http.server
import shutil
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--out', type=Path, required=True)
out = parser.parse_args().out
out.mkdir(parents=True,exist_ok=True)
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass
server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=ROOT))
threading.Thread(target=server.serve_forever, daemon=True).start()
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
    for name, width, height, multiplier, count in [('desktop',1280,850,'1.15',8),('mobile',390,844,'1.55',4)]:
        page=browser.new_page(viewport={'width':width,'height':height}, reduced_motion='reduce')
        errors=[]
        page.on('pageerror',lambda error: errors.append(str(error)))
        page.goto(f'http://127.0.0.1:{server.server_port}/')
        assert page.locator('#count').inner_text() == '8'
        slider=page.locator('#slider')
        slider.focus()
        slider.press('ArrowRight')
        assert page.locator('#out').inner_text() == '1.005×'
        slider.fill(multiplier)
        assert page.locator('#count').inner_text()==str(count)
        page.get_by_text('Load split diagonal energies').click()
        options=page.locator('#phase option')
        options.nth(8).wait_for(state='attached')
        assert options.count()==9,options.count()
        page.locator('#phase').select_option(index=2)
        assert page.locator('#count').inner_text()=='5'
        assert page.locator('#out').inner_text()=='0.705696×'
        page.locator('h1').scroll_into_view_if_needed()
        page.evaluate('window.scrollTo(0,0)')
        page.screenshot(path=out/(name+'.png'),full_page=True)
        count=5
        page.get_by_text('Edit directed edges',exact=True).click()
        editor=page.locator('#editor')
        original=editor.input_value()
        editor.fill('0,1,A\n90,1,A\n180,1,A')
        page.get_by_text('Apply directions',exact=True).click()
        assert 'Unbounded' in page.locator('#error').inner_text()
        assert page.locator('#count').inner_text()==str(count)
        editor.fill(original.replace('Diagonal','Cut'))
        page.get_by_text('Apply directions',exact=True).click()
        page.locator('#family').select_option('Cut')
        assert page.locator('#count').inner_text()=='8' and not page.locator('#error').inner_text()
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        assert not errors, errors
        print(name,width,height,'slider, invalid recovery, seven events, narrow five-edge phase, imported family, layout passed')
        page.close()
    browser.close()
server.shutdown()
