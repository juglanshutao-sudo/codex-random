"""Check the counter, shot title and displayed RGBA at both seconds of a two-frame replay."""
import argparse
import functools
import hashlib
import json
import shutil
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path

from browser_check import Quiet, ROOT
from playwright.sync_api import sync_playwright

def snapshot(page):
    result=page.evaluate("""() => ({
        counter:document.querySelector('#time').value,shot:document.querySelector('#shotName').textContent,
        plate:document.querySelector('#plate').toDataURL(),play:document.querySelector('#play').textContent
    })""")
    result['plate']=hashlib.sha256(result['plate'].encode()).hexdigest()
    return result

def check(out):
    scene=json.loads((ROOT/'examples/the-last-window.json').read_text())
    scene.update(frames=2,fps=1,relief=[{**scene['relief'][0],'blend':'hold'},{**scene['relief'][-1],'frame':1,'blend':'hold'}],
                 lights=scene['lights'][:1], shots=[scene['shots'][0],{**scene['shots'][-1],'frame':1}])
    with ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=ROOT)) as server,sync_playwright() as p:
        threading.Thread(target=server.serve_forever,daemon=True).start()
        browser=p.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
        page=browser.new_page()
        page.goto(f'http://127.0.0.1:{server.server_port}/')
        page.locator('#file').set_input_files({'name':'replay.json','mimeType':'application/json','buffer':json.dumps(scene).encode()})
        page.wait_for_function("document.querySelector('#time').value==='001 / 002'")
        first=snapshot(page)
        page.locator('#next').click()
        last=snapshot(page)
        page.clock.install(time=1_800_000_000_000)
        page.clock.pause_at(1_800_000_001_000)
        page.locator('#play').evaluate('(button) => button.click()')
        page.clock.run_for(350)
        early=snapshot(page)
        page.clock.run_for(730)
        later=snapshot(page)
        page.clock.run_for(1000)
        end=snapshot(page)
        browser.close();server.shutdown()
    same=lambda a,b:all(a[k]==b[k] for k in ('counter','shot','plate'))
    ok=same(first,early) and same(last,later) and same(last,end) and 'Play' in end['play']
    data=dict(passed=ok,known_first=first,known_last=last,ms350=early,ms1080=later,ms2080=end)
    out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(data,indent=2)+'\n')
    print(data);return ok

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('out',type=Path)
    raise SystemExit(0 if check(parser.parse_args().out) else 1)
