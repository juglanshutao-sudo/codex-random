"""Visit every ending by ordinary browser controls, close it, and reread the casefile."""
import json
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from pathlib import Path
from playwright.sync_api import sync_playwright,expect

ROUTES={
    'silence':['silence'],
    'note':['ledger','note'],
    'token':['teacher','token'],
    'signed':['shop','back','ledger','ferry','signed'],
    'correct':['ledger','back','shop','back','teacher','correct'],
}
OUT=Path('evidence')
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass

with ThreadingHTTPServer(('127.0.0.1',0),Quiet) as server,sync_playwright() as pw:
    Thread(target=server.serve_forever,daemon=True).start()
    url=f'http://127.0.0.1:{server.server_port}/'
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    results={}
    for ending,route in ROUTES.items():
        ctx=browser.new_context(viewport={'width':390,'height':844},reduced_motion='reduce',has_touch=True)
        page=ctx.new_page()
        page.goto(url)
        for action in route:
            if action=='back':
                page.locator('#undo').tap()
                page.locator('#accept').tap()
                expect(page.locator('#chapter')).to_have_text('那一栏，写着零。')
            else:
                page.locator('[data-to="'+action+'"]').tap()
        expect(page.locator('#casefile')).to_be_visible()
        old=page.evaluate("localStorage.getItem('baishao.paper-recourse.v1')")
        assert json.loads(old)['trail'][-1]==ending
        page.close()
        page=ctx.new_page()
        page.goto(url)
        page.locator('#casefile summary').focus()
        page.keyboard.press('Enter')
        expect(page.locator('#filingSummary')).to_be_visible()
        trace=page.locator('#paperTrail').inner_text()
        sources=page.locator('#sourceList button').all_inner_texts()
        for source in page.locator('#sourceList button').all():
            source.tap()
            expect(page.locator('#modal')).to_be_visible()
            page.keyboard.press('Escape')
            expect(page.locator('#modal')).to_be_hidden()
        assert page.evaluate("localStorage.getItem('baishao.paper-recourse.v1')")==old
        if ending=='correct':
            assert sum('从撤回处带回' in entry for entry in sources)==2
            assert sum('卷上段落' in entry for entry in sources)==1
            page.locator('#casefile').scroll_into_view_if_needed()
            page.screenshot(path=OUT/'v3-mobile-casefile.png')
        results[ending]={'route':route,'title':page.locator('#chapter').inner_text(),'paper':trace,'sources':sources,'preserved':True}
        ctx.close()
    browser.close()
print(json.dumps(results,ensure_ascii=False,indent=2))
