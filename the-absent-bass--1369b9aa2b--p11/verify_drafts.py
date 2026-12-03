"""Regression checks for movement drafts, saved auditions, and asynchronous transport."""
import argparse
import functools
import http.server
import json
import shutil
import threading
import tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parent
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*args):pass

def check(out):
    server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=ROOT))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=shutil.which('chromium') or None,args=['--no-sandbox'])
        pg=b.new_page(viewport={'width':360,'height':740})
        pg.goto(f'http://127.0.0.1:{server.server_port}');pg.wait_for_function('score.length')
        nav=pg.locator('nav button')
        def state():return pg.evaluate('({chapter,position,cues,mask:stateAt(stamp())})')
        pg.locator('#reed').click();pg.locator('#play').click();pg.wait_for_function('playing')
        nav.first.click();assert pg.evaluate('playing')
        pg.locator('#play').click();before=state();nav.first.click();assert state()==before
        nav.nth(1).click();pg.locator('#felt').click();second=state();nav.first.click();assert state()==before
        pg.locator('#save').click();nav.nth(1).click();assert state()==second
        pg.once('dialog',lambda d:d.dismiss());pg.locator('#save').click();assert pg.evaluate('saved().chapter')==0
        pg.locator('#replay').click();pg.wait_for_function('playing')
        assert pg.locator('#felt').is_disabled() and pg.evaluate('chapter')==0
        pg.locator('#back').click();assert state()==second
        pg.once('dialog',lambda d:d.accept());pg.locator('#save').click();assert pg.evaluate('saved().chapter')==1
        pg.once('dialog',lambda d:d.dismiss());pg.locator('#reset').click();assert state()==second
        pg.once('dialog',lambda d:d.accept());pg.locator('#reset').click();assert state()['mask']==3 and pg.evaluate('saved().cues[0].mask')==2
        pending=[]
        pg.route('**/3-*.flac',lambda route:pending.append(route))
        nav.nth(2).click();pg.locator('#play').click();pg.wait_for_function('loading')
        nav.first.click();assert state()==before
        while len(pending)<2:pg.wait_for_timeout(10)
        for item in pending:item.continue_()
        pg.wait_for_timeout(250);assert not pg.evaluate('playing || loading') and state()==before
        log={'chromium':b.version,'regression_retap_paused':before,'retap_while_playing':True,'cross_chapter_restored':second,
             'saved_audition_return_preserves_draft':True,'accept_cancel_overwrite_and_reset':True,'late_decode_did_not_start_other_chapter':True}
        out.mkdir(exist_ok=True,parents=True);(out/'drafts.json').write_text(json.dumps(log,indent=2)+'\n')
        pg.screenshot(path=out/'mobile-draft.png',full_page=True)
        b.close()
    server.shutdown()
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,default=Path(tempfile.gettempdir())/'absent-bass-drafts');check(parser.parse_args().output)
