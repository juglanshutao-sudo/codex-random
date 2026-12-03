"""Two browser performances against a separate physical-script lookup."""
import json
from pathlib import Path
import sys
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from urllib.parse import quote
from playwright.sync_api import sync_playwright
from build import ROOT,browser
from check import extract,tabletop
parser=argparse.ArgumentParser()
parser.add_argument('--out',type=Path,default=ROOT/'evidence/v3')
args=parser.parse_args()
args.out.mkdir(exist_ok=True,parents=True)
books=extract()
class ProjectPage(SimpleHTTPRequestHandler):
    def do_GET(self):
        prefix='/'+quote(ROOT.name)+'/'
        if not self.path.startswith(prefix):
            return self.send_error(404)
        self.path='/'+self.path[len(prefix):]
        super().do_GET()
    def log_message(self, *args):
        pass

srv=ThreadingHTTPServer(('127.0.0.1',0),partial(ProjectPage,directory=str(ROOT)))
Thread(target=srv.serve_forever,daemon=True).start()
with sync_playwright() as p:
    b=browser(p)
    for bits,viewport,label in [([0]*4,dict(width=1280,height=900),'desktop'),([1,0,0,0],dict(width=390,height=844),'small'),([0,0,1,0],dict(width=1280,height=900),'scarf-bowl'),([1,0,1,0],dict(width=390,height=844),'scarf-pit')]:
        ctx=b.new_context(viewport=viewport,is_mobile=viewport['width']<500,has_touch=viewport['width']<500,device_scale_factor=1)
        page=ctx.new_page()
        errors=[]
        page.on('pageerror',lambda e: errors.append(str(e)))
        page.goto(f'http://127.0.0.1:{srv.server_port}/{quote(ROOT.name)}/index.html')
        page.evaluate('document.fonts.ready')
        page.screenshot(path=str(args.out/(label+'.png')))
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        paper=tabletop(books,bits)
        for i,row in enumerate(paper):
            assert page.locator('#scene h2').inner_text()==row['title']
            assert row['heard'] in page.locator('.cue').inner_text()
            if 'witness' in row:
                assert page.locator('.memory p').inner_text()==row['witness']
            if i==4:
                page.screenshot(path=str(args.out/(label+'-ending.png')))
                break
            choice=page.locator('.choice').nth(bits[i])
            assert choice.inner_text()==row['spoken']
            if viewport['width']<500: choice.tap()
            else: choice.focus(); page.keyboard.press('Enter')
            if i==1:
                page.reload()
                assert page.locator('#scene h2').inner_text()==paper[2]['title']
                page.get_by_text('退回上一次交麦').click()
                assert page.locator('#scene h2').inner_text()==paper[1]['title']
                page.locator('.choice').nth(bits[i]).click()
        page.get_by_text('收播并看节目单').click()
        assert page.locator('.program li').count()==5
        page.screenshot(path=str(args.out/(label+'-program.png')))
        with page.expect_download() as dl: page.get_by_text('下载本场节目单').click()
        downloaded=Path(dl.value.path()).read_text()
        assert all(row['spoken'] in downloaded for row in paper)
        assert all(row['witness'] in downloaded for row in paper if 'witness' in row)
        (args.out/(label+'-program.txt')).write_text(downloaded)
        page.reload()
        assert page.locator('.program li').count()==5
        page.get_by_text('再演一场').click()
        assert page.locator('#scene h2').inner_text()==paper[0]['title']
        page.evaluate("localStorage.clear();sessionStorage.setItem('dijiao-rehearsal-draft-v2','{'); localStorage.setItem('dijiao-late-broadcast-route-v1','{')")
        page.reload()
        assert page.locator('#scene h2').inner_text()==paper[0]['title']
        assert not errors
        ctx.close()
        print(label, '5 paper / browser scenes matched; download, reload, undo, restart and corrupt storage passed')
    b.close()
srv.shutdown()
srv.server_close()
