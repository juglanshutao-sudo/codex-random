"""Regressions for independent review findings and the interactive column study."""
import json
import os
import shutil
from pathlib import Path
from functools import partial
from threading import Thread
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass

def capture(p,name):
    if os.environ.get('CAPTURE')=='1':
        p.screenshot(path=ROOT/'evidence'/name,animations='disabled')
def go_chamber(p,title):
    p.locator('#chambers').click()
    p.get_by_role('button',name=title,exact=False).click()
def size(p):
    return p.evaluate('[innerWidth, document.documentElement.scrollWidth]')
def inspect_v1(p):
    go_chamber(p,'Twin Galleries')
    p.locator('#hint').click()
    clue=p.locator('#hint-text').inner_text()
    return {'viewport':size(p),'fourthClue':clue}

with ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(ROOT))) as server, sync_playwright() as pw:
    Thread(target=server.serve_forever,daemon=True).start()
    url=f'http://127.0.0.1:{server.server_port}'
    browser=pw.chromium.launch(headless=True,executable_path=os.getenv('CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
    ctx=browser.new_context(is_mobile=True,has_touch=True,viewport={'width':320,'height':700},reduced_motion='reduce')
    p=ctx.new_page();p.goto(url)
    review=inspect_v1(p)
    print(json.dumps(review),flush=True)
    assert review['viewport']==[320,320], review['viewport']
    assert 'Double' in review['fourthClue'] and 'pairs of distinct' not in review['fourthClue']
    # Longest heading and artwork occupy non-overlapping horizontal bands.
    for chamber in ['Twin Galleries','Inner Passage','Watchtower']:
        go_chamber(p,chamber)
        assert p.evaluate("""() => {
          const hero=document.querySelector('.hero'), title=document.querySelector('h1');
          const text=document.createRange();text.selectNodeContents(title);
          const art=hero.getBoundingClientRect().left+parseFloat(getComputedStyle(hero,'::after').left);
          return Array.from(text.getClientRects()).every(r=>r.right<=art+1);
        }"""),chamber
    go_chamber(p,'Twin Galleries')
    capture(p,'phone-320.png')
    # A saved first-generation clue should be corrected without losing the player's move.
    p.keyboard.press('t');p.keyboard.press('5')
    p.evaluate("""() => {const k='palace-of-sums.1', state=JSON.parse(localStorage[k]);
      state.chambers.twins.note='At the right edge, O + O ends in R. Try pairs of distinct digits with an even sum before reducing it modulo seven.';
      localStorage[k]=JSON.stringify(state)}""")
    p.reload();expect(p.locator('#hint-text')).to_contain_text('Double');expect(p.locator('#assigned')).to_contain_text('1 / 6')
    p.locator('#undo').tap()
    p.locator('#study').tap();expect(p.locator('.study-formula')).to_have_text('O + O + 0 → R')
    expect(p.locator('.study-scenario')).to_have_count(0)
    p.locator('#explore').tap();expect(p.locator('.study-position')).to_have_text('Choice 1 of 6')
    p.locator('#case-next').tap();p.locator('#case-next').tap()
    expect(p.locator('.study-scenario')).to_contain_text('O = 3, R = 6')
    assert size(p)==[320,320]
    p.get_by_role('button',name='Try these digits').tap()
    expect(p.locator('#assigned')).to_contain_text('2 / 6')
    p.reload();p.locator('#undo').tap();expect(p.locator('#assigned')).to_contain_text('0 / 6')
    # A locally valid alternative survives the study, then the rest of the puzzle can rule it out.
    p.locator('#study').tap();p.locator('#explore').tap();p.get_by_role('button',name='Try these digits').tap()
    expect(p.locator('#feedback')).to_contain_text('O = 1, R = 2')
    p.keyboard.press('r');p.keyboard.press('4');p.locator('#study').tap();p.locator('#explore').tap()
    expect(p.locator('#dialog-body')).to_contain_text('No local choice fits')
    p.locator('#close').tap()
    go_chamber(p,'Dawn Gate')
    expect(p.locator('#assigned')).to_contain_text('0 / 4')
    p.set_viewport_size({'width':1280,'height':800});capture(p,'fresh-final.png')
    p.keyboard.press('y');p.keyboard.press('0');p.keyboard.press('b');p.keyboard.press('3')
    p.locator('#key-A').click();capture(p,'desktop-final.png')
    p.locator('#study').click();p.locator('#study-col').select_option('1')
    expect(p.locator('#dialog-body')).to_contain_text('Decimal total 6 writes 2 in base 4 and sends 1 left.')
    p.locator('#explore').click();expect(p.locator('.study-scenario')).to_contain_text('Write 2 for A')
    capture(p,'column-study.png')
    p.locator('#close').click()
    p.set_viewport_size({'width':390,'height':844});p.evaluate('scrollTo(0,0)');capture(p,'mobile-final.png')
    p.set_viewport_size({'width':320,'height':700})
    p.keyboard.press('a');p.keyboard.press('2');p.keyboard.press('d');p.keyboard.press('1')
    p.locator('#check').tap();expect(p.locator('#dialog-title')).to_have_text('Chamber decoded');assert size(p)==[320,320]
    print('PASS 320px play, study and ending; long title clearance, corrected old-save clue, six repeated-letter local possibilities, optional preview, exact arithmetic/visibility, multi-letter trial, atomic undo after reload and impossible partial row.')
    ctx.close();browser.close()
