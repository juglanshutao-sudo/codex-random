import json
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from playwright.sync_api import sync_playwright

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args): pass

server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=sys.argv[1]))
Thread(target=server.serve_forever, daemon=True).start()
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
    page = b.new_page(viewport={'width':390,'height':844},has_touch=True)
    page.goto(f'http://127.0.0.1:{server.server_port}/')
    state = lambda: page.evaluate("JSON.parse(localStorage.getItem('bearoff.club.match.v1'))")
    page.locator('#board [data-from="4"]').tap()
    options = page.locator('#options button')
    print('opening from 4:',options.all_text_contents())
    options.get_by_text('4 → off (4)',exact=True).tap()
    s = state()
    page.reload()
    print('persisted:',state()==s,'remaining:',s['g']['remaining'],'my stats:',page.locator('#myStats').inner_text())
    page.locator('#hint').click()
    print('hint:',page.locator('#advice').inner_text())
    page.locator('#rules').click()
    page.keyboard.press('Escape')
    print('escape closed rules:',not page.locator('#modal').is_visible())
    exact_seen = False
    for i in range(200):
        if state()['g']['winner'] is not None: break
        if page.locator('#action').is_visible():
            page.locator('#action').click()
        else:
            if not exact_seen and sum(state()['g']['boards'][0])<=3:
                page.locator('#hint').click()
                print('in-game exact hint:',page.locator('#advice').inner_text())
                assert 'Exact finish' in page.locator('#advice').inner_text()
                exact_seen = True
            page.locator('#board [data-from]').first.click()
            page.locator('#options button').first.click()
    print('winner:',page.locator('#phase').inner_text(),'score:',state()['score'])
    assert exact_seen
    finished=state()['g']
    page.locator('#action').click()
    print('new round:',state()['g']['round'],'starting side:',state()['g']['turn'])
    page.reload()
    page.locator('#replay').click()
    page.locator('#gameChoice').select_option('0')
    page.locator('#next').focus()
    page.keyboard.press('Enter')
    print('replay after Enter:',page.locator('#pager').inner_text(),'focus:',page.evaluate('document.activeElement.tagName+"#"+document.activeElement.id'))
    page.keyboard.press('Enter')
    print('after second Enter:',page.locator('#pager').inner_text())
    while page.locator('#next').is_enabled(): page.locator('#next').click()
    print('archive terminal:',page.locator('#caption').inner_text(),page.locator('#pager').inner_text(),'live round:',state()['g']['round'])
    for malformed in ('{',):
        page.evaluate("(v)=>localStorage.setItem('bearoff.club.match.v1', v)",malformed)
        page.reload()
        print('corrupt save:',page.locator('#storage').inner_text())
    # Partial semantic corruption: a syntactically valid, impossible running game.
    bad=state()
    bad['g']['boards'][0]=[0]*6
    bad['g']['history'][-1]['boards'][0]=[0]*6
    page.evaluate("(v)=>localStorage.setItem('bearoff.club.match.v1', v)",json.dumps(bad))
    page.reload()
    print('zero-checker active save:',page.locator('#phase').inner_text(),'legal:',page.locator('#board [data-from]').count(),'action visible:',page.locator('#action').is_visible())
    print('semantic recovery:',page.locator('#storage').inner_text())
    assert 'replaced' in page.locator('#storage').inner_text() and page.locator('#board [data-from]').count()>0
    b.close()
server.shutdown()
