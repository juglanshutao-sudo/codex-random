"""Play the independent review scenarios. --baseline records the unmodified V1 behavior."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import json
import os
import shutil
import sys
from playwright.sync_api import sync_playwright

baseline = '--baseline' in sys.argv
draw_only = '--draw-only' in sys.argv
project = Path(__file__).resolve().parent.parent
root=Path(os.environ.get('CORNER_KING_ROOT',project))
out = project / 'evidence'
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

def start(p, scenario):
    p.locator('#setupbtn').click()
    p.select_option('#start',scenario)
    p.select_option('#opponent','duo')
    p.locator('#config .primary').click()

def move(p, f, t):
    p.locator(f'[data-cell="{f}"]').click()
    target = p.locator(f'[data-cell="{t}"]')
    assert 'legal' in target.get_attribute('class').split()
    target.click()

def agree(p):
    p.locator('#drawbtn').click()
    p.locator('#confirmAction').click()
    assert p.locator('#status').inner_text() == '双方和局'

def shot(p, name):
    p.evaluate('scrollTo(0,0)')
    p.screenshot(path=out / (name + '.png'), animations='disabled')

def entries(p):
    return p.locator('#log .entry').all_inner_texts()

def witness(p):
    return p.locator('#cue').inner_text(), p.locator('#witness').inner_text() if p.locator('#witness').count() else ''

def highlight(p, selector):
    return p.locator(selector).evaluate_all('(cells) => cells.map(c => c.dataset.cell)')

def main():
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(root)))
    Thread(target=server.serve_forever,daemon=True).start()
    try:
        with sync_playwright() as pw:
            binary=os.environ.get('CHROMIUM_PATH') or shutil.which('chromium')
            browser=pw.chromium.launch(executable_path=binary,args=['--no-sandbox'])
            ctx=browser.new_context(viewport={'width':1360,'height':900},reduced_motion='reduce',accept_downloads=True)
            p=ctx.new_page()
            errors=[]
            p.on('pageerror',lambda e:errors.append(str(e)))
            p.goto(f'http://127.0.0.1:{server.server_port}')
            p.locator('#board .K').wait_for()
            print('Chromium',browser.version)
            start(p,'fork')
            move(p,'D3','D6')
            pre=entries(p)
            assert len(pre)==1 and '夹吃 2' in pre[0]
            agree(p)
            post=entries(p)
            print('End of game',post)
            if baseline:
                assert len(post)==1 and '议和' in post[0] and '夹吃 2' not in post[0]
            else:
                assert len(post)==2 and post[0]==pre[0] and '议和' in post[1]
                assert p.locator('#ply').inner_text()=='共 1 手'
                p.locator('#back').click()
                assert p.locator('#status').inner_text()=='攻方行棋'
                assert p.locator('.capture').count()==2
                assert entries(p)[0]==pre[0]
                p.locator('#forward').click()
                assert p.locator('#status').inner_text()=='双方和局'
            shot(p,'before-agreement' if baseline else 'v2-agreement')
            p.reload()
            assert entries(p)==post
            with p.expect_download() as event:
                p.locator('#savebtn').click()
            package=Path(event.value.path()).read_bytes()
            exported=json.loads(package)
            assert exported['draw'] and exported['moves']==[['D3','D6']]
            start(p,'opening')
            agree(p)
            if baseline:
                assert p.locator('#ply').inner_text()=='第 0 手'
            else:
                assert p.locator('#ply').inner_text()=='共 0 手'
                assert len(entries(p))==1 and '议和' in entries(p)[0]
                p.locator('#back').click()
                assert p.locator('#ply').inner_text()=='初始局面'
                p.locator('#forward').click()
                assert p.locator('#status').inner_text()=='双方和局'
                p.locator('#file').set_input_files({'name':'legacy.json','mimeType':'application/json','buffer':package})
                p.locator('#notice').filter(has_text='逐手校验').wait_for()
                assert entries(p)==post
            print('Zero-move agreement:',p.locator('#position').inner_text() if baseline else 'opening and agreement navigable; previous one-move export imported')
            if draw_only: return
            p.set_viewport_size({'width':390,'height':844})
            start(p,'ring')
            move(p,'F10','F9')
            cue,path=witness(p)
            print('F9',cue,path)
            if not baseline:
                assert 'F8' in path and '边线' in path
                assert 'F8' in highlight(p,'.sq.passage') and 'F9' not in highlight(p,'.sq.passage')
            shot(p,'before-gap' if baseline else 'v3-gap')
            start(p,'ring')
            move(p,'F10','F8')
            assert p.locator('.ring').count()==8 and p.locator('#status').inner_text()=='攻方胜利'
            if not baseline:
                assert '8' in witness(p)[1] and 'F8' in witness(p)[1]
                shot(p,'v3-closed')
            start(p,'escape')
            move(p,'D11','C11')
            cue,path=witness(p)
            print('C11',cue,path)
            if not baseline:
                assert 'C11' in path and 'A11' in path
                assert set(highlight(p,'.sq.passage'))=={'C11','B11','A11'}
                assert p.locator('#status').inner_text()=='攻方行棋'
            shot(p,'before-edge' if baseline else 'v3-edge')
            start(p,'escape')
            p.locator('[data-cell="D11"]').click()
            if not baseline:
                assert p.locator('.legal.winmove').count()==1 and highlight(p,'.legal.winmove')==['A11']
                shot(p,'v3-choice')
            p.locator('[data-cell="A11"]').click()
            assert p.locator('#status').inner_text()=='守方胜利'
            if not baseline:
                assert 'A11' in witness(p)[1]
                shot(p,'v3-escape')
                p.locator('#back').click()
                p.locator('#forward').click()
                assert 'A11' in witness(p)[1] and p.locator('.sq.trail').count()==4
                p.set_viewport_size({'width':320,'height':640})
                assert p.evaluate('document.documentElement.scrollWidth <= innerWidth')
            assert not errors,errors
            print('PASS comparisons and replay, no browser errors')
            browser.close()
    finally:
        server.shutdown()
        server.server_close()

if __name__=='__main__':
    main()
