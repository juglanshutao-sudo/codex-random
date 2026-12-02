"""Real browser acceptance. Requires Python Playwright, Chromium, and loopback binding."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from tempfile import TemporaryDirectory
import argparse, json, zipfile
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('--zip', type=Path)
parser.add_argument('--evidence', type=Path)
parser.add_argument('--chromium', default='/usr/bin/chromium')
args = parser.parse_args()

class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args): pass

def run(directory, temporary):
    srv = ThreadingHTTPServer(('127.0.0.1',0),partial(QuietHandler,directory=str(directory)))
    Thread(target=srv.serve_forever,daemon=True).start()
    url = f'http://127.0.0.1:{srv.server_port}'
    records = []
    def shot(p,name):
        p.locator('#fish').evaluate('(img)=>img.decode()')
        if args.evidence:
            args.evidence.mkdir(parents=True, exist_ok=True)
            p.screenshot(path=str(args.evidence/(name+'.png')))
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=args.chromium,args=['--no-sandbox'])
        for width,height,label in [(1280,840,'desktop'),(390,844,'mobile'),(320,700,'narrow')]:
            page=b.new_page(viewport={'width':width,'height':height},reduced_motion='reduce',has_touch=width<600)
            errs=[];page.on('pageerror',lambda err:errs.append(str(err)))
            page.goto(url);page.wait_for_selector('#bid')
            assert page.evaluate('document.documentElement.scrollWidth')==width
            if label!='narrow':shot(page,label)
            page.locator('#calc').click();assert '39 币' in page.locator('#content').inner_text()
            page.keyboard.press('Escape'); assert not page.locator('#modal').is_visible()
            page.locator('#bid').fill('1000');page.locator('#submit').click()
            assert page.locator('#msg').inner_text()
            page.locator('#pass').click();assert page.locator('#sell').count()==0
            assert page.locator('#close').inner_text().startswith('收市')
            if label=='mobile':shot(page,'mobile-empty')
            page.reload();assert page.locator('#close').is_visible()
            page.locator('#manage').click()
            with page.expect_download() as down: page.locator('#export').click()
            path=Path(temporary)/(label+'.json');down.value.save_as(path)
            saved=json.loads(path.read_text());assert saved['actions']==[{'bid':0}]
            page.locator('#file').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':b'{"game":"invalid"}'})
            assert '导入失败' in page.locator('#error').inner_text()
            page.locator('#new').click();assert page.locator('#bid').is_visible()
            page.locator('#bid').fill('35');page.locator('#submit').click();assert page.locator('#sell').is_visible()
            page.locator('#sell').select_option('1')
            if label=='mobile':shot(page,'mobile-stock')
            page.locator('#close').click();assert page.locator('.crate.full').count()==2
            page.locator('#journal').click()
            page.locator('#trial').fill('0');page.locator('#compare').click();assert '对岸商行得货' in page.locator('#trialresult').inner_text()
            page.locator('#dismiss').click();assert page.locator('.crate.full').count()==2
            page.locator('#manage').click();page.locator('#file').set_input_files(str(path))
            page.wait_for_selector('#close');assert page.locator('#sell').count()==0
            page.locator('#close').click()
            for day in range(2,9):
                assert int(page.locator('#daynum').inner_text())==day
                page.locator('#submit').click();page.locator('#close').click()
            assert '航季' in page.locator('#actiontitle').inner_text()
            if label=='desktop':shot(page,'desktop-finish')
            page.locator('#inspect').click();assert page.locator('[data-day]').count()==8
            page.locator('[data-day="0"]').click();page.locator('#trial').fill('35');page.locator('#compare').click()
            assert '你得货' in page.locator('#trialresult').inner_text()
            page.locator('#dismiss').click()
            page.reload();assert page.locator('#inspect').is_visible()
            assert page.evaluate('document.documentElement.scrollWidth')==width and not errs
            records.append({'viewport':[width,height],'gameover':page.locator('#actiontitle').inner_text(),'console_errors':errs,'imported_actions':saved['actions'],'ledger_days':8})
            page.close()
        b.close()
    srv.shutdown()
    print(json.dumps(records,ensure_ascii=False,indent=2))
with TemporaryDirectory() as temp:
    directory=root
    if args.zip:
        directory=Path(temp)/'unpacked'
        with zipfile.ZipFile(args.zip) as z:z.extractall(directory)
    run(directory,temp)
