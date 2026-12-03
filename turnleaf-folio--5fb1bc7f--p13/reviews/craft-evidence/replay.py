"""From a frozen project root: python /path/to/replay.py FRESH_OUTPUT_DIR"""
from pathlib import Path
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
import json, sys, subprocess, fitz
from playwright.sync_api import sync_playwright

out = Path(sys.argv[1]).resolve()
out.mkdir()
def run(*cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    print('$', *cmd, 'exit', p.returncode, (p.stdout+p.stderr).strip()[:500])
    return p
source = json.loads(Path('examples/tidebook.json').read_text())
assert run('node', 'tools/build.cjs', 'examples/tidebook.json', out/'a').returncode == 0
second = dict(format='turnleaf/1', title='另一册', author='评审', rows=1, cols=2,
              windows={'L':[[1,1]],'R':[[1,2]]}, states=[
                  dict(name='开',folds=[],lines=[['底甲','底乙']]),
                  dict(name='左',folds=['L'],lines=[['左乙','底乙']]),
                  dict(name='右',folds=['R'],lines=[['底甲','右甲']]),
                  dict(name='双',folds=['L','R'],lines=[['左乙','右甲']])])
(out/'b.json').write_text(json.dumps(second, ensure_ascii=False))
assert run('node', 'tools/build.cjs', out/'b.json', out/'b').returncode == 0
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=out))
Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport=dict(width=390,height=844))
    page.goto(url+'a/index.html')
    page.locator('.st').nth(4).click()
    page.locator('[data-r="1"][data-c="1"]').click()
    print('phone 390', page.locator('#detail').inner_text().splitlines()[:4])
    text=page.locator('#editing').input_value()
    page.locator('#editing').fill(text.replace('夜色','暮色'))
    page.locator('#apply').click()
    print('conflict',page.locator('#problems').inner_text())
    page.locator('#exportBtn').click()
    print('print disabled',page.locator('[data-out=print]').is_disabled(),'JSON enabled',page.locator('[data-out=json]').is_enabled())
    page.locator('#close').click()
    page.locator('#editing').fill(text)
    page.locator('#apply').click()
    page.goto(url+'b/index.html')
    print('same origin second: embedded=',json.loads(page.locator('#initial').text_content())['title'],'visible=',page.locator('#title').inner_text(),'states=',page.locator('.st').count())
    page.set_viewport_size(dict(width=1160,height=800))
    page.screenshot(path=out/'wrong-project.png')
    page.locator('#file').set_input_files(out/'b.json')
    page.wait_for_function("document.querySelector('#title').textContent==='另一册'")
    page.locator('.st').nth(3).click()
    print('explicitly reopened',page.locator('#title').inner_text(),page.locator('#plate').inner_text().splitlines())
    page.locator('#exportBtn').click()
    for kind,name in [('json','saved.json'),('print','print.html'),('book','book.html')]:
        with page.expect_download() as d:page.locator('[data-out='+kind+']').click()
        d.value.save_as(out/name)
    print('recipe equal',json.loads((out/'saved.json').read_text())==second)
    for name in ('print','book'):
        page.goto(url+name+'.html'); page.evaluate('document.fonts.ready')
        page.pdf(path=out/(name+'.pdf'),prefer_css_page_size=True,print_background=True)
        with fitz.open(out/(name+'.pdf')) as doc:print(name,'pages',len(doc))
    browser.close()
print('predicate: fresh project + same origin must show embedded title or ask to open older draft')
assert run('python','tools/press_oracle.py','--pdf',out/'print.pdf','--recipe',out/'saved.json','--reader',out/'book.pdf').returncode==0
server.shutdown()
