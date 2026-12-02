import threading,json, pathlib,shutil, functools
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright,expect
out=pathlib.Path(__file__).parent
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(pathlib.Path.cwd())))
threading.Thread(target=server.serve_forever,daemon=True).start()
url='http://127.0.0.1:'+str(server.server_port)+'/index.html'
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
    print('Chromium',browser.version)
    seen=[]
    for w in [320,335,360,390]:
        ctx=browser.new_context(viewport=dict(width=w,height=800),is_mobile=True,has_touch=True,device_scale_factor=1)
        page=ctx.new_page()
        if w in (335,390):
            # Change the sealed answer only in the test HTTP response to show
            # that a draft ray is invariant as the true recorded result changes.
            def swap(route):
                data=route.fetch()
                route.fulfill(response=data,body=data.text()+'\nplates[0].answer="///";\n')
            page.route('**/levels.js',swap)
        page.goto(url)
        m=page.evaluate("()=>[document.documentElement.clientWidth,document.documentElement.scrollWidth,document.querySelector('#help').getBoundingClientRect().right]")
        assert m[0]==w and m[1]==w and m[2]<=w,m
        page.locator('#help').tap();expect(page.locator('#rules')).to_be_visible();page.keyboard.press('Escape')
        page.select_option('#level','2');page.select_option('#level','0')
        page.locator('#p0').tap()
        btn=page.locator('button.trace-btn')
        expect(btn).to_be_disabled()
        before=page.locator('#count').inner_text()
        for i in range(3): page.locator('#s'+str(i)).tap()
        btn.tap()
        text=page.locator('#feedback').inner_text()
        expected='11' if w in (335,390) else '03'
        assert text=='Your layout: 01 → 11. Recorded exit: '+expected+'. Cells (row,column): (1,1) → (2,1).',text
        svg=page.locator('.ray polyline').evaluate_all("(lines)=>lines.map(x=>x.getAttribute('points'))")
        assert len(svg)==2 and page.locator('#count').inner_text()==before
        seen.append(svg)
        page.evaluate('window.scrollTo(0,0)')
        if w==320:page.screenshot(path=out/'narrow-mismatch.png',full_page=True)
        print(w,m,'recorded',expected,'draft route',svg,text)
        page.locator('#s1').tap();expect(page.locator('.ray')).to_have_count(0)
        ctx.close()
    assert all(s==seen[0] for s in seen)
    browser.close()
server.shutdown()
