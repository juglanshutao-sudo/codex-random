"""Two routes on each viewport using keyboard or touch. Retain screenshots and AX facts."""
import argparse
import functools
import json
import os
import shutil
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
from browser import Quiet,ROOT

def select_cell(page,selector,cell,phone):
    field=page.locator(selector)
    if phone:
        field.select_option(label=cell)
        return
    field.focus()
    page.keyboard.press('Home')
    labels=field.locator('option').all_text_contents()
    for _ in range(labels.index(cell)):
        page.keyboard.press('ArrowDown')
    assert field.locator('option:checked').inner_text()==cell

def exercise(browser,url,out,phone):
    mode='mobile' if phone else 'desktop'
    page=browser.new_page(viewport={'width':390 if phone else 1280,'height':844 if phone else 900},
                          is_mobile=phone,has_touch=phone)
    errors=[]
    page.on('pageerror',lambda error:errors.append(str(error)))
    page.goto(url)
    def activate(selector):
        target=page.locator(selector)
        if phone: target.tap()
        else: target.focus();page.keyboard.press('Enter')
    def split(blue,other):
        select_cell(page,'#dest-blue',blue,phone)
        select_cell(page,'#dest-other',other,phone)
        activate('#split')
    def roster():
        return page.get_by_role('region',name='四球球位').aria_snapshot()
    def check_pos(color,point,status):
        assert f'{color} {point} {status}' in roster(),roster()
    activate('[data-i="2"]')
    assert not page.locator('#study').is_visible()
    page.locator('#roster').focus()
    assert page.evaluate('document.activeElement.id')=='roster'
    opening=roster()
    for row in [('蓝球','A6','主球'),('红球','B6','活球 · 可碰'),('黄球','D5','活球'),('黑球','H3','活球')]:
        check_pos(*row)
    activate('[data-ball="1"]')
    check_pos('红球','B6','活球 · 待贴')
    split('C6','B5')
    check_pos('蓝球','C6','主球')
    check_pos('红球','B5','死球')
    activate('[data-i="0"]');activate('[data-ball="1"]');split('D5','C4');activate('#gate')
    middle=page.locator('#note').inner_text()
    assert 'F4 → F3' in middle and '黄球 F5' in middle and 'D5' not in middle
    activate('[data-ball="2"]');split('F4','I5');activate('#gate')
    win=page.locator('#note').inner_text()
    assert 'F3' in win and '6 杆' in win and 'D5' not in win
    check_pos('蓝球','F3','主球')
    assert not page.locator('#end').is_enabled()
    # Frame the result and current lawn note together even on the narrow viewport.
    page.locator('.fieldfoot').scroll_into_view_if_needed()
    if phone: page.locator('.fieldfoot').evaluate("e=>e.scrollIntoView({block:'start'})")
    else: page.evaluate('window.scrollTo(0, 230)')
    page.screenshot(path=out/(mode+'-win.png'))
    activate('[data-i="1"]');activate('[data-ball="1"]');split('D5','C6')
    assert not page.locator('#study').is_visible()
    activate('#gate')
    assert '断连' in page.locator('#controls').inner_text()
    assert '已过 1 门' in page.locator('#note').inner_text()
    check_pos('红球','C6','活球')
    before=page.evaluate('localStorage.getItem("pioneer-lawn.v1")')
    activate('#result-study')
    actual=page.locator('#study-actual').inner_text()
    assert '红球 C6' in actual and '过门后断连' in actual
    select_cell(page,'#study-other','F5',phone)
    trial=page.locator('#study-trial').inner_text()
    assert '过门后可借红球 F5' in trial
    assert page.locator('#study-trial li').first.inner_text().splitlines()[-2:]==['1 步','可借']
    study_ax=page.locator('#study-dialog').aria_snapshot()
    assert '试算 · 红球 F5' in study_ax
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    if phone: page.wait_for_timeout(450)  # Let Chromium's touch highlight fade.
    page.screenshot(path=out/(mode+'-study.png'))
    page.keyboard.press('Escape')
    assert not page.locator('#study-dialog').is_visible()
    assert page.evaluate('localStorage.getItem("pioneer-lawn.v1")')==before
    page.reload();activate('#result-study')
    assert '红球 C6' in page.locator('#study-actual').inner_text()
    activate('[aria-label="关闭接应球复盘"]')
    activate('#undo')
    assert not page.locator('#study').is_visible()
    assert not errors,errors
    page.close()
    return {'viewport':mode,'openingAccessibility':opening,'afterFirstGate':middle,'winNote':win,
            'lostActual':actual,'alternate':trial,'studyAccessibility':study_ax,
            'savedJournalUnchanged':True,'studyAfterUndo':'hidden','pageErrors':errors}

def main(out):
    out.mkdir(parents=True,exist_ok=True)
    with ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=ROOT)) as server:
        threading.Thread(target=server.serve_forever,daemon=True).start()
        try:
            with sync_playwright() as api:
                exe=os.environ.get('CHROMIUM') or shutil.which('chromium') or shutil.which('chromium-browser')
                browser=api.chromium.launch(executable_path=exe,args=['--no-sandbox'])
                results=[exercise(browser,f'http://127.0.0.1:{server.server_port}',out,phone) for phone in [False,True]]
                print(json.dumps({'chromium':browser.version,'runs':results},ensure_ascii=False,indent=2))
                browser.close()
        finally: server.shutdown()

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True)
    main(p.parse_args().out)
