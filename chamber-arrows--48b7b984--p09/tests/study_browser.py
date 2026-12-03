"""Real pointer and touch tests for the overlay key and the interactive branch viewer."""
import argparse
import json
import os
import shutil
import threading
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
from browser import ROOT, Quiet, SAVED

def overlay(browser, url, output):
    ctx = browser.new_context(viewport={'width':390, 'height':844}, is_mobile=True, has_touch=True)
    page = ctx.new_page()
    page.goto(url)
    fixture = json.loads((ROOT/'examples/compact-game.json').read_text())
    for move in fixture['history'][:4]:
        for cell in move:
            page.locator(f'[data-i="{cell}"]').tap()
    assert not page.locator('#zoneKey').is_visible()
    page.tap('#map')
    assert '第 5 手 · 白方选后' in page.inner_text('#pieceCount')
    assert page.locator('#pieceCount').bounding_box()['y'] < page.locator('#board').bounding_box()['y']
    assert page.locator('#zoneKey span').count() == 4 and page.locator('#zoneKey').is_visible()
    assert '双方共享' in page.inner_text('#zoneKey') and page.locator('.cell.territory-shared').count()
    page.evaluate('scrollTo(0,0)')
    page.screenshot(path=str(output/'overlay-phone.png'))
    page.tap('#map')
    assert not page.locator('#zoneKey').is_visible()
    page.set_viewport_size({'width':320,'height':700})
    page.select_option('#tableChoice','divide')
    page.tap('#yes')
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    head = page.locator('#pieceCount').bounding_box()
    assert head['x']+head['width'] <= 320
    print('390×844: 4 touch turns; explicit turn 5 above board; four owner swatches shown with overlay and hidden when off. 320px study selection and turn summary fit.')
    ctx.close()

def study(browser, url, output):
    from verify_branch import verify_branch
    for mobile in (False,True):
        ctx=browser.new_context(viewport={'width':360 if mobile else 1280,'height':780 if mobile else 850},
                                is_mobile=mobile,has_touch=mobile)
        page=ctx.new_page()
        errors=[]
        page.on('pageerror',lambda exc: errors.append(str(exc)))
        page.goto(url)
        page.select_option('#tableChoice','keyhole')
        click=page.tap if mobile else page.click
        for i in (6,5,0):
            click(f'[data-i="{i}"]')
        saved=page.evaluate('(k)=>localStorage.getItem(k)',SAVED)
        click('#reviewLast')
        assert page.inner_text('#branchWinner')=='黑方可强制获胜'
        assert '实战' in page.inner_text('[data-wall="0"]')
        assert page.locator('[data-wall="0"]').get_attribute('aria-pressed')=='true'
        assert '白胜 · 3 手' in page.inner_text('.best-line')
        for _ in range(3): click('#branchNext')
        assert page.inner_text('#previewStep')=='变化 4 / 4'
        assert '白方无着' in page.inner_text('#previewCaption')
        click('#branchBack')
        assert page.inner_text('#previewStep')=='变化 3 / 4'
        with page.expect_download() as received:
            click('#downloadBranch')
        bad_path=output/'keyhole-a4-proof.json'
        received.value.save_as(str(bad_path))
        record=json.loads(bad_path.read_text())
        assert verify_branch(record)>0
        assert record['win'] is False and record['plies']==4
        click('[data-wall="6"]')
        assert '白方可强制获胜' in page.inner_text('#branchWinner')
        assert page.inner_text('#previewStep')=='变化 1 / 3'
        with page.expect_download() as received:
            click('#downloadBranch')
        good_path=output/'keyhole-c3-proof.json'
        received.value.save_as(str(good_path))
        record=json.loads(good_path.read_text())
        assert verify_branch(record)>0 and record['win'] and record['plies']==3
        click('#branchNext');click('#branchNext')
        assert '黑方无着' in page.inner_text('#previewCaption')
        assert page.evaluate('(k)=>localStorage.getItem(k)',SAVED)==saved
        page.select_option('#compareSlide','6,3')
        assert page.inner_text('#branchWinner')=='黑方可强制获胜'
        page.select_option('#compareSlide','6,5')
        click('[data-wall="0"]')
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        assert page.locator('#dialog').evaluate('(d)=>d.scrollWidth<=d.clientWidth')
        page.screenshot(path=str(output/('compare-phone.png' if mobile else 'compare-desktop.png')))
        click('#closeDialog')
        assert page.evaluate('(k)=>localStorage.getItem(k)',SAVED)==saved
        click('#reviewLast');click('[data-wall="6"]');click('#loadLine')
        for _ in range(3): click('#redo')
        assert page.inner_text('#turn')=='白方获胜'
        click('#reviewLast')
        assert '实战' in page.inner_text('[aria-pressed="true"][data-wall]')
        with page.expect_download() as received:
            click('#downloadBranch')
        deep_path=output/'keyhole-last-proof.json'
        received.value.save_as(str(deep_path))
        terminal=json.loads(deep_path.read_text())
        assert len(terminal['prefix'])==2 and verify_branch(terminal)==1
        assert not errors, errors
        print(('360px touch' if mobile else '1280px mouse')+': compared c3–b3/a4 (Black in 4) with c3–b3/c3 (White in 3), changed slide, scrubbed each line to terminal, closed without changing saved game, loaded the alternative and verified 3 downloaded certificates.')
        ctx.close()

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--overlay-only',action='store_true')
    args=parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=ROOT))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    url='http://127.0.0.1:'+str(server.server_port)+'/'
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=os.getenv('CHROMIUM_BIN') or shutil.which('chromium'),args=['--disable-dev-shm-usage'])
        print('Chromium',browser.version)
        if args.overlay_only:
            overlay(browser,url,args.output)
        else:
            study(browser,url,args.output)
        browser.close()
    server.shutdown()

if __name__=='__main__':
    main()
