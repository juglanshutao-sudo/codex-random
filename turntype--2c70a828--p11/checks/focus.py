"""Verify the first keyboard mark and its half-turned coordinates."""
from argparse import ArgumentParser
from pathlib import Path
import hashlib
import json
import os
import shutil
import threading

from playwright.sync_api import sync_playwright
from browser import ROOT, server, state

parser=ArgumentParser(description=__doc__)
parser.add_argument('--baseline',action='store_true',help='record the known V1 failure')
args=parser.parse_args()
out=Path(os.environ.get('TURNTYPE_EVIDENCE', ROOT/'evidence/v2'))
out.mkdir(parents=True,exist_ok=True)
with server(0) as http, sync_playwright() as pw:
    threading.Thread(target=http.serve_forever,daemon=True).start()
    browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1366,'height':900})
    page.goto(f'http://127.0.0.1:{http.server_port}/')
    page.locator('#new').click()
    page.locator('[data-sample=no]').click()
    page.locator('#flip').click()
    page.locator('#pairs button').first.click()
    page.locator('#overlay').focus()
    page.keyboard.press('Tab')
    assert page.evaluate("document.activeElement.id")=='board'
    pre=state(page)['project']
    outline=page.locator('#board rect[stroke="#2684b1"]')
    initial=outline.count()
    if initial:
        assert (outline.get_attribute('x'),outline.get_attribute('y'))==('3.08','4.08')
    page.screenshot(path=out/('before-focus.png' if args.baseline else 'after-focus.png'))
    page.keyboard.press('Enter')
    post=state(page)['project']
    changed=[[s,x,y] for s in range(2) for y in range(9) for x in range(7)
             if pre['grids'][s][y][x]!=post['grids'][s][y][x]]
    assert changed==[[1,3,4]]
    page.keyboard.press('ArrowRight')
    page.keyboard.press('ArrowUp')
    assert (outline.get_attribute('x'),outline.get_attribute('y'))==('4.08','3.08')
    page.keyboard.press('Enter')
    assert state(page)['project']['grids'][1][5][2]=='1'
    page.keyboard.press('Tab')
    assert outline.count()==0
    expected=0 if args.baseline else 1
    assert initial==expected,(initial,expected)
    info={'stage':'V1 reproduction' if args.baseline else 'V2 regression','application_sha256':hashlib.sha256((ROOT/'app.js').read_bytes()).hexdigest(),
          'cursor_before_first_mark':initial,'changed_front_slot_x_y':changed,'next_reverse_xy':[4,3],'next_front_slot_x_y':[1,2,5],'cursor_after_leaving':0,'browser':browser.version}
    name='before.json' if args.baseline else 'after.json'
    (out/name).write_text(json.dumps(info,indent=2)+'\n')
    print(json.dumps(info));browser.close()
