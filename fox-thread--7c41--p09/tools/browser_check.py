"""Exercise normal UI entry points and save screenshots. Requires Playwright + Chromium."""
import functools
import json
import os
from pathlib import Path
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from playwright.sync_api import sync_playwright
root = Path(__file__).resolve().parents[1]
out = root / 'evidence'
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args): pass
server = ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=root))
Thread(target=server.serve_forever, daemon=True).start()
url = f'http://127.0.0.1:{server.server_port}/'
checks = []
try:
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get('CHROMIUM', '/usr/bin/chromium'),args=['--no-sandbox'])
        tab = browser.new_page(viewport={'width':1365,'height':900},reduced_motion='reduce')
        errors = []
        tab.on('pageerror',lambda err:errors.append(str(err)))
        tab.goto(url)
        assert tab.title().startswith('Fox Thread')
        def swatch(t,c):return t.locator(f'[data-dye="{c}"]')
        def arc(t,i):return t.locator(f'#arcs [data-arc="{i}"]')
        assert arc(tab,0).is_disabled()
        swatch(tab,2).click();arc(tab,1).click()
        assert 'clue for B' in tab.locator('#note').inner_text()
        tab.locator('#undo').click();assert 'blank' in arc(tab,1).get_attribute('aria-label')
        swatch(tab,1).click();tab.locator('.tag[data-arc="1"] circle').click()
        assert 'Indigo' in arc(tab,1).get_attribute('aria-label')
        tab.screenshot(path=out/'desktop.png',full_page=True)
        tab.reload();assert 'Indigo' in arc(tab,1).get_attribute('aria-label')
        tab.locator('#hint').click();assert 'Only C' in tab.locator('#note').inner_text()
        swatch(tab,2).click();arc(tab,2).focus();tab.keyboard.press('Enter')
        assert 'Plate complete' in tab.locator('#note').inner_text()
        tab.locator('#replay').click()
        assert 'move 0' in tab.locator('#note').inner_text()
        tab.locator('#scrub').focus();tab.keyboard.press('End')
        assert 'move 2' in tab.locator('#note').inner_text()
        tab.locator('#close-replay').click();tab.locator('#undo').click();tab.locator('#redo').click()
        assert 'Plate complete' in tab.locator('#note').inner_text()
        tab.locator('#guide').click();assert tab.locator('dialog').is_visible()
        tab.keyboard.press('Escape');assert not tab.locator('dialog').is_visible()
        checks.extend(['Locked clue, contradiction and undo','SVG direct input and keyboard letter input','Reload restored exact move and dye','Context hint, win, reversible replay and redo','Guide dialog and Escape'])
        solutions=json.loads((out/'solver.json').read_text())['plates']
        for i in range(1,4):
            tab.locator('#plates').select_option(str(i))
            for k,c in enumerate(solutions[i]['solution']):
                if not arc(tab,k).is_disabled():
                    swatch(tab,c).click();arc(tab,k).click()
            assert 'Plate complete' in tab.locator('#note').inner_text()
            assert len(tab.locator('.ledger-row.valid').all())==solutions[i]['crossings']
        tab.screenshot(path=out/'ninefold.png',full_page=True)
        with tab.expect_popup() as popup:tab.locator('a[href="cards.html"]').click()
        cards=popup.value;cards.wait_for_load_state();assert cards.locator('article').count()==4
        cards.pdf(path=out/'plates.pdf',prefer_css_page_size=True,print_background=True)
        checks.extend(['All four plates solved through controls','Four printable cards opened and printed to PDF'])
        mobile=browser.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,device_scale_factor=1,reduced_motion='reduce')
        mobile.goto(url)
        swatch(mobile,1).tap();arc(mobile,1).tap()
        mobile.evaluate('scrollTo(0,0)')
        mobile.screenshot(path=out/'mobile.png',full_page=True)
        mobile.locator('#plates').select_option('3')
        swatch(mobile,2).tap();arc(mobile,1).tap()
        assert 'Ochre' in arc(mobile,1).get_attribute('aria-label')
        assert mobile.evaluate('document.documentElement.scrollWidth===innerWidth')
        assert not errors
        checks.extend(['390px touch flow, no horizontal overflow','Zero uncaught desktop browser errors'])
        print(json.dumps({'browser':browser.version,'desktop':[1365,900],'mobile':[390,844],'checks':checks},indent=2))
        browser.close()
finally:
    server.shutdown()
