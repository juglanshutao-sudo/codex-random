"""Exercise public controls in a real Chromium. Writes only into the supplied evidence folder."""
import json
import os
import sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[1]
out=Path(sys.argv[1])
out.mkdir(parents=True,exist_ok=True)
url='http://rack.test/index.html'
assets={'index.html':'text/html','engine.js':'text/javascript','app.js':'text/javascript','style.css':'text/css'}

def open_game(page):
    def local_asset(route):
        address=urlsplit(route.request.url)
        name=address.path.lstrip('/')
        if address.hostname=='rack.test' and name in assets:
            route.fulfill(body=(root/name).read_bytes(),content_type=assets[name]+'; charset=utf-8')
        else:
            route.abort()
    page.route('**/*',local_asset)
    page.goto(url,wait_until='domcontentloaded',timeout=10000)
    page.wait_for_selector('[data-cell]')
    assert page.evaluate("location.origin")=='http://rack.test'

with sync_playwright() as p:
    # In a clean installation Playwright uses its own matching Headless Shell.
    local_shell=root/'.local-browser/chrome-headless-shell-linux64/chrome-headless-shell'
    executable=os.environ.get('CHROMIUM') or (str(local_shell) if local_shell.exists() else None)
    browser=p.chromium.launch(executable_path=executable,args=['--disable-crashpad-for-testing'])
    ctx = browser.new_context(viewport={'width': 1280, 'height': 850}, device_scale_factor=1)
    pg = ctx.new_page()
    errors = []
    pg.on('pageerror', lambda e: errors.append(str(e)))
    open_game(pg)
    pg.locator('[data-pitch="2"]').click()
    pg.locator('[data-dir="-1"]').click()
    pg.locator('[data-cell="0"]').click()
    assert pg.locator('#calc').inner_text() == '3×2 + 7 + 5 = 18'
    pg.locator('#place').click()
    pg.wait_for_function("document.querySelectorAll('.entry').length===2")
    old_save=pg.evaluate("localStorage.getItem('rack-reckon/1')")
    old_entries=pg.locator('#ledger').inner_text()
    assert len(json.loads(old_save)['rounds'][0])==2
    pg.reload()
    pg.wait_for_selector('.entry')
    assert pg.locator('#ledger').inner_text()==old_entries
    assert pg.evaluate("localStorage.getItem('rack-reckon/1')")==old_save
    pg.locator('[data-cell="0"]').click()
    assert pg.locator('#place').is_disabled()
    def legal():
        for btn in pg.locator('#pitches button').all():
            btn.click()
            for direction in pg.locator('#dirs button').all():
                direction.click()
                for cell in pg.locator('.tooth:not(.o0):not(.o1)').all():
                    cell.click()
                    if pg.locator('#place').is_enabled():
                        return
        raise AssertionError('no legal move through UI')
    legal()
    pg.locator('#stageName').click()
    pg.screenshot(path=out/'desktop.png')
    for stage in range(3):
        for _ in range(5):
            pg.wait_for_function("!document.querySelector('#endControls').hidden || document.querySelector('#turnText').textContent !== '电脑正在落齿…'")
            if pg.locator('#endControls').is_visible():
                break
            legal()
            pg.locator('#place').click()
        assert pg.locator('#endControls').is_visible()
        if stage<2:
            pg.locator('#nextBtn').click()
    result=pg.locator('#standing').inner_text()
    pg.screenshot(path=out/'finish.png')
    pg.locator('#recordsBtn').click()
    with pg.expect_download() as download:
        pg.locator('#export').click()
    download.value.save_as(out/'campaign.json')
    pg.locator('#file').set_input_files(out/'campaign.json')
    pg.wait_for_selector('#fwdStep')
    steps=0
    while pg.locator('#fwdStep').is_enabled():
        pg.locator('#fwdStep').click()
        steps+=1
    final_scores=[int(pg.locator('#score'+str(i)).inner_text()) for i in range(2)]
    pg.locator('#nextBtn').click()
    assert final_scores == [int(pg.locator('#score'+str(i)).inner_text()) for i in range(2)]
    pg.locator('#recordsBtn').click()
    pg.locator('#file').set_input_files({'name':'broken.json','mimeType':'application/json','buffer':b'{"format":"invalid"}'})
    pg.wait_for_function("document.querySelector('#fileMsg').textContent.includes('无法打开')")
    pg.locator('#closeModal').click()
    mobile=browser.new_context(viewport={'width':390,'height':844},device_scale_factor=1,has_touch=True,is_mobile=True)
    screen=mobile.new_page()
    open_game(screen)
    screen.locator('#newBtn').tap()
    screen.locator('#duoMode').tap()
    def choose(page,first,pitch,direction):
        page.locator(f'[data-cell="{first-1}"]').tap()
        page.locator(f'[data-pitch="{pitch}"]').tap()
        page.locator(f'[data-dir="{direction}"]').tap()
    for first,pitch,direction in [(1,1,-1),(5,2,1)]:
        choose(screen,first,pitch,direction)
        screen.locator('#place').tap()
    choose(screen,6,2,1)
    assert screen.locator('#path').inner_text()=='位置 06 → 08 → 10'
    assert '距目标 1' in screen.locator('#result').inner_text()
    screen.locator('#analyze').tap()
    replies=screen.locator('#replyRows .response-row').all_inner_texts()
    locks=screen.locator('#lockRows .response-row').all_inner_texts()
    assert any('04 → 03 → 02' in row and '距目标 0' in row for row in replies)
    assert any('06 → 04 → 02' in row and '靛蓝胜' in row for row in locks)
    screen.wait_for_timeout(350)  # allow the touch highlight to clear before capture
    screen.screenshot(path=out/'comparison.png')
    screen.locator('[data-lock]').filter(has_text='06 → 04 → 02').tap()
    assert screen.locator('.entry').count()==2
    assert screen.locator('#path').inner_text()=='位置 06 → 04 → 02'
    assert '封死盘面' in screen.locator('#block').inner_text()
    assert '距目标 5' in screen.locator('#result').inner_text()
    font_size=screen.locator('.slot-id').first.evaluate("e=>parseFloat(getComputedStyle(e).fontSize)")
    assert font_size>=11
    assert screen.locator('#place').is_enabled()
    width=screen.evaluate("document.documentElement.scrollWidth")
    assert width==390
    screen.evaluate("window.scrollTo(0,0)")
    screen.screenshot(path=out/'mobile.png',full_page=True)
    screen.locator('#place').tap()
    assert '齿路锁死' in screen.locator('#endText').inner_text()
    assert screen.locator('#endTitle').inner_text()=='靛蓝赢下本局'
    assert not errors, errors
    print(json.dumps(dict(browser=browser.version,transport='Playwright route.fulfill / HTTP',origin='http://rack.test',refreshRestoration=True,desktop=[1280,850],mobile=[390,844],
           mobileDocumentWidth=width,positionFontPx=font_size,opponentReplies=replies,immediateLocks=locks,adoptedLock='06 → 04 → 02',exportedTurns=[len(x) for x in json.loads((out/'campaign.json').read_text())['rounds']],
           result=result,finalScores=final_scores,replaySteps=steps,uncaughtErrors=errors),
           ensure_ascii=False,indent=2))
    browser.close()
