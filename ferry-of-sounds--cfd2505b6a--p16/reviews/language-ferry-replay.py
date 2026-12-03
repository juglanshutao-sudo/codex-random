"""Start from the game entrance, solve with displayed controls, and revisit an archive."""
from pathlib import Path
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from playwright.sync_api import sync_playwright
root=Path(sys.argv[1] if len(sys.argv)>1 else '.').resolve()
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass
srv=ThreadingHTTPServer(('127.0.0.1',0), partial(Quiet,directory=root))
Thread(target=srv.serve_forever,daemon=True).start()
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
    page=browser.new_page(viewport={'width':375,'height':812})
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto(f'http://127.0.0.1:{srv.server_port}/')
    def button(name):
        return page.get_by_role('button',name=name,exact=True)
    def click(selector):
        page.locator(selector).click()
    def message():
        return page.locator('#message').inner_text()
    def chain(*ids):
        for s in ids: click(f'[data-card="{s}"]')
    def guess(sole):
        click(f'[data-verdict="{0 if sole else 1}"]')
        click('#examine')
    def sign(*predictions):
        for i,word in enumerate(predictions):
            page.locator('.envelope').nth(i).get_by_role('button',name=word,exact=True).click()
        click('#stamp')
    def trace():
        return [x.inner_text() for x in page.locator('.trail .phon').all()]
    def report(text):
        print(text,flush=True)

    assert page.locator('[data-port="1"]').is_disabled()
    page.locator('#guide').focus();page.keyboard.press('Enter');assert page.locator('dialog').is_visible()
    page.keyboard.press('Escape');assert not page.locator('dialog').is_visible()
    # First ask an uninformative word, then try reverse order on the diagnostic word.
    click('[data-ask="0"]');report(message())
    chain('arch','lift');guess(True);assert '区分' in message()
    click('[data-ask="1"]')
    assert trace()==['soke','soke','soki']
    guess(True);report(message());assert 'sochi' in message() and 'soki' in message()
    chain('arch','arch');assert trace()==['soke','soki','sochi']
    page.reload();assert trace()==['soke','soki','sochi']
    assert page.evaluate('document.documentElement.scrollWidth===innerWidth')
    guess(True);click('#stamp');assert '各需' in message()
    sign('tamusi','chiri');assert '缆扣' in message()
    sign('tamuchi','chiri');report(page.locator('.resultnote').inner_text());click('#next')
    # Test environment removed rather than created.
    click('[data-ask="2"]');chain('hush','round');assert trace()==['nasi','nashi','nashu']
    guess(True);report(message());assert 'nashu' in message() and 'nasu' in message()
    chain('hush','hush');assert trace()==['nasi','nasu','nasu']
    guess(True);sign('mosu','shiru');click('#next')
    def third(first,second):
        click('[data-ask="0"]');chain(first,second)
        observed=trace()
        guess(True);assert '另一种' in message()
        guess(False);sign('tsakan','lun')
        report((observed,page.locator('.resultnote').inner_text()))
        return observed
    assert third('close','burst')==['tom','ton','tson']
    click('#retry')
    assert third('burst','close')==['tom','tsom','tson']
    page.reload();assert page.locator('.ending').is_visible()
    # Reopen a prior completed folio, then return to the final folio without submitting again.
    click('[data-port="1"]');click('#retry')
    click('[data-port="2"]')
    report(('after reviewing port 2',page.locator('.route').inner_text(),page.locator('.ending h3').inner_text()))
    click('#again');assert page.locator('[data-port="2"]').is_disabled()
    assert not errors,errors
    print('PASS')
    browser.close()
srv.shutdown()
srv.server_close()
