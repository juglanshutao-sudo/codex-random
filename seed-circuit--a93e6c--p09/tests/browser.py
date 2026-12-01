"""Run native controls in Chromium; test-only requirements Python Playwright and Chromium."""
import json
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[1]
class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass
server=ThreadingHTTPServer(('127.0.0.1',4109),partial(QuietHandler,directory=root))
threading.Thread(target=server.serve_forever,daemon=True).start()
url='http://127.0.0.1:4109/' 
evidence=root/'evidence'
report={}
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1280,'height':960},reduced_motion='reduce')
    errors=[]
    page.on('pageerror',lambda e: errors.append(str(e)))
    page.goto(url)
    page.locator('.pit').first.wait_for()
    page.screenshot(path=evidence/'desktop-v3.png',full_page=True)
    assert '末坑落成 3 粒，留 1 收 2 金粟' in page.locator('#hint').inner_text()
    page.locator('#study').click()
    page.locator('#studyPit').select_option('3')
    assert 'D → E → F' in page.locator('.trace').inner_text()
    assert '落成 4 粒' in page.locator('.trace').inner_text()
    page.locator('#usePit').click()
    assert page.locator('[data-pit="3"]').get_attribute('aria-pressed')=='true' and page.locator('#round').inner_text()=='01'
    def press_until(css,limit=40):
        for _ in range(limit):
            if page.locator(css).evaluate('el=>el===document.activeElement'): return
            page.keyboard.press('Tab')
        raise AssertionError('Tab failed to reach '+css)
    page.locator('#rules').focus()
    press_until('#rules')
    page.keyboard.press('Enter')
    assert page.locator('dialog').is_visible()
    page.keyboard.press('Escape')
    press_until('[data-pit="0"]')
    for _ in range(3): page.keyboard.press('ArrowRight')
    assert page.locator('[data-pit="3"]').get_attribute('aria-pressed')=='true'
    press_until('#act')
    page.keyboard.press('Enter')
    assert '收获 3 金粟' in page.locator('#hint').inner_text()
    page.reload()
    assert '收获 3 金粟' in page.locator('#hint').inner_text()
    page.locator('#act').click()
    page.wait_for_function('document.querySelector("#round").textContent==="02"')
    for step,(pit,slot) in enumerate([(2,2),(0,-1),(2,-1),(3,-1),(0,-1),(4,-1),(3,-1)],start=2):
        page.locator(f'[data-pit="{pit}"]').click()
        page.locator('#act').click()
        if slot<0: page.locator('#act').click()
        else:
            before=page.evaluate('JSON.stringify(localStorage)')
            page.locator('#study').click()
            assert page.locator('.study-option').count()==3
            assert page.locator('.study-option strong').all_text_contents()==['总分 4','总分 6','总分 8']
            assert '净增 4 分' in page.locator('.study-option').last.inner_text()
            page.screenshot(path=evidence/'study-v3.png',full_page=True)
            page.locator('#close').click()
            assert page.evaluate('JSON.stringify(localStorage)')==before
            page.screenshot(path=evidence/'delivery-v3.png',full_page=True)
            order=page.locator(f'[data-slot="{slot}"]')
            assert order.is_enabled() and '磨坊配粮' in order.inner_text()
            order.click()
        if step<8:
            page.wait_for_function('n=>document.querySelector("#round").textContent===n',arg=f'{step+1:02}')
    page.wait_for_function('document.querySelector("#stage").textContent==="本季结算"')
    scores=page.locator('.scorehead b').all_text_contents()
    assert scores==['11','8']
    page.locator('#logToggle').click()
    assert page.locator('.entry').count()==16
    history=page.locator('.entry').all_inner_texts()
    page.reload()
    assert page.locator('.scorehead b').all_text_contents()==scores
    assert '你赢得本季' in page.locator('#hint').inner_text()
    page.screenshot(path=evidence/'end-v3.png',full_page=True)
    page.locator('#study').click()
    page.locator('#studyTurn').select_option('2')
    assert '实战从 C 起手，交「磨坊配粮」' in page.locator('.actual').inner_text()
    assert page.locator('.study-option strong').all_text_contents()==['总分 4','总分 6','总分 8']
    page.locator('#studyPit').select_option('0')
    assert page.locator('.trace b').inner_text().startswith('A →')
    page.locator('#close').click()
    assert page.locator('.scorehead b').all_text_contents()==scores
    page.locator('#act').click()
    page.locator('#same').click()
    assert page.locator('#lot').inner_text()=='LOT 001'
    assert page.locator('.amount').all_text_contents()==['3','1','4','2','2','3','1','4']
    page.locator('#season').click();page.locator('#next').click()
    assert page.locator('#lot').inner_text()=='LOT 002'
    assert page.locator('.amount').all_text_contents()!=['3','1','4','2','2','3','1','4']
    report.update(scores=scores,finalHistoryNewestFirst=history,keyboardSowing=True,pendingReload=True,finishedReload=True,sameAndNewSeason=True)
    mobile=browser.new_page(viewport={'width':360,'height':800},device_scale_factor=1,has_touch=True,is_mobile=True,reduced_motion='no-preference')
    mobile.on('pageerror',lambda e:errors.append(str(e)))
    mobile.goto(url)
    mobile.screenshot(path=evidence/'mobile-v3.png',full_page=True)
    assert mobile.evaluate('document.documentElement.scrollWidth===innerWidth')
    mobile.locator('[data-pit="3"]').tap()
    mobile.locator('#act').tap()
    mobile.wait_for_function('document.querySelector("#stage").textContent.includes("交货")')
    mobile.locator('#act').tap()
    mobile.wait_for_function('document.querySelector("#round").textContent==="02"')
    mobile.locator('[data-pit="2"]').tap();mobile.locator('#act').tap()
    mobile.locator('#jump').tap()
    assert mobile.locator('.order.ready').first.evaluate('e=>e===document.activeElement')
    mobile.locator('[data-slot="2"]').tap()
    mobile.wait_for_function('document.querySelector("#round").textContent==="03"')
    assert '8'==mobile.locator('.scorehead b').first.inner_text()
    outcomes=json.loads((evidence/'outcomes-v3.json').read_text())
    verified={}
    for kind,fixture in outcomes.items():
        # Restore LOT 001 with a clean browser tab for each distinct human transcript.
        page.close()
        page=browser.new_page(viewport={'width':360,'height':640},is_mobile=True,has_touch=True,reduced_motion='reduce')
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto(url)
        for turn,(pit,slot) in enumerate(fixture['actions']):
            page.locator(f'[data-pit="{pit}"]').tap()
            page.locator('#act').tap()
            page.locator('#act' if slot<0 else f'[data-slot="{slot}"]').tap()
            if turn<7:
                page.wait_for_function("n=>document.querySelector('#round').textContent===n",arg=f'{turn+2:02}')
        page.wait_for_function("document.querySelector('#stage').textContent==='本季结算'")
        assert list(map(int,page.locator('.scorehead b').all_text_contents()))==fixture['scores']
        expected={'win':'你赢得本季','draw':'双方同分','loss':'园丁赢得本季'}[kind]
        assert expected in page.locator('#hint').inner_text()
        page.locator('#logToggle').tap()
        assert page.locator('.entry').count()==16
        if kind=='draw':
            page.locator('#study').tap()
            page.locator('#studyTurn').select_option('0')
            page.wait_for_timeout(450)  # Allow Chromium's transient touch highlight to fade.
            page.screenshot(path=evidence/'mobile-review-v3.png')
            page.locator('#close').tap()
        verified[kind]=fixture['scores']
    # Fixture copied from V1's F/hold -> C/first-order actual game.
    page.evaluate("""localStorage.setItem('seed-circuit.a93e6c.v1',JSON.stringify({seed:1,actions:[[5,-1],[2,0]],pending:null}))""")
    page.reload()
    assert page.locator('#round').inner_text()=='02'
    assert list(map(int,page.locator('.amount').all_text_contents()))==[1,1,0,3,3,1,1,5]
    assert page.locator('.scorehead b').all_text_contents()==['3','3']
    report.update(legacyDecisionPreserved=True,counterfactualDidNotMutate=True,studyScores=[4,6,8],reviewFromActualMove=True,outcomes=verified)
    assert not errors
    report.update(touchSowingAndDelivery=True,mobileViewport=[360,800],desktopViewport=[1280,960],pageErrors=errors,browser=browser.version)
    browser.close()
print(json.dumps(report,indent=2,ensure_ascii=False))
