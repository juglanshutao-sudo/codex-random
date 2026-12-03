"""Exercise the original two-tab failure through the public UI."""
import argparse
import json
from pathlib import Path
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from threading import Thread
from playwright.sync_api import sync_playwright
from build import ROOT,browser
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
parser=argparse.ArgumentParser()
parser.add_argument('--expect-v1-loss',action='store_true')
parser.add_argument('--out',type=Path,default=ROOT/'evidence/v3')
args=parser.parse_args()
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(ROOT)))
Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
with sync_playwright() as p:
    b=browser(p)
    ctx=b.new_context()
    a,old=ctx.new_page(),ctx.new_page()
    a.goto(url);old.goto(url)
    for i in (1,0,1,0): a.locator('.choice').nth(i).click()
    a.get_by_text('收播并看节目单').click()
    a.reload()
    assert a.locator('.program li').count()==5
    old.locator('.choice').first.click()
    a.reload()
    result=dict(original_after_old_edit=a.locator('#scene h2').inner_text(),old_progress=old.locator('#scene h2').inner_text())
    if args.expect_v1_loss: assert result['original_after_old_edit']=='瓷沿的缺口'
    else:
        assert a.locator('.program li').count()==5
        old.reload();assert old.locator('#scene h2').inner_text()=='瓷沿的缺口'
        old.locator('#archive summary').click()
        assert old.locator('#archive .saved').count()==1
        with old.expect_download() as dl: old.locator('#archive button').first.click()
        text=dl.value.path().read_text()
        assert '桃核' in text and '旧围巾' in text
        fresh=ctx.new_page();fresh.goto(url)
        assert fresh.locator('.program li').count()==5
        fresh.get_by_text('再演一场').click()
        for i in (0,0,1,0): fresh.locator('.choice').nth(i).click()
        fresh.get_by_text('收播并看节目单').click()
        assert fresh.locator('#archive .saved').count()==2
        old.reload()
        assert old.locator('#scene h2').inner_text()=='瓷沿的缺口'
        assert old.locator('#archive .saved').count()==2
        old.screenshot(path=str(args.out/'two-tabs.png'))
        result.update(completed_programmes=2,first_archived_export='桃核 → 旧围巾',reopened_latest=True)
        ctx.close()
        legacy=b.new_context()
        page=legacy.new_page();page.goto(url)
        page.evaluate("sessionStorage.clear();localStorage.clear();localStorage.setItem('dijiao-late-broadcast-route-v1',JSON.stringify({choices:[1,0,1,0],finished:true}))")
        page.reload()
        assert page.locator('.program li').count()==5
        assert page.locator('#archive .saved').count()==1
        with page.expect_download() as dl: page.get_by_text('下载本场节目单').click()
        recovered = dl.value.path().read_text()
        assert '桃核' in recovered and '旧围巾' in recovered and '我从信封外' not in recovered
        result['v1_recovery_without_new_lines']=True
    print(json.dumps(result,ensure_ascii=False,indent=2))
    b.close()
server.shutdown();server.server_close()
