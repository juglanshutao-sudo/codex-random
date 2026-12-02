"""Drive public controls and check state, persistence, imported files and victory."""
from pathlib import Path
import json,sys
from playwright.sync_api import sync_playwright
from serve import site
root=Path(__file__).resolve().parents[1]
version=sys.argv[1] if len(sys.argv)>1 else 'v3'
with site(root) as url, sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    ctx=browser.new_context(viewport={'width':1280,'height':800},reduced_motion='reduce')
    page=ctx.new_page()
    errors=[]
    page.on('pageerror',lambda err:errors.append(str(err)))
    page.goto(url)
    def click(id): page.locator('#'+id).click()
    def bulb(row,pos):return page.locator(f'.socket[data-bank="{row}"][data-pos="{pos}"]')
    def storage():return page.evaluate("JSON.parse(localStorage.getItem('footlight-kayles-v1'))")
    bulb(1,1).focus(); page.keyboard.press('Space');page.keyboard.press('ArrowRight');page.keyboard.press('Enter')
    assert page.locator('.socket[aria-pressed=true]').count()==2
    click('commit');page.wait_for_function("document.querySelectorAll('.entry').length === 2")
    assert storage()['game']['moves'][0]==[1,1,2]
    print('Keyboard pair B2–B3 and legal automatic house response:',storage()['game']['moves'])
    before=storage();page.reload();assert storage()==before
    click('hintBtn');assert page.locator('#math').is_visible();click('math');click('reveal')
    assert page.locator('.socket[aria-pressed=true]').count()>0
    click('replayBtn')
    accepted=storage()
    if version=='v3':
        click('swing');assert 'forced win slipped away' in page.locator('#panel').inner_text()
        page.screenshot(path=root/'evidence'/'v3-cue-analysis.png',full_page=True)
        for control,verdict in [('actualLine','House wins'),('alternateLine','You win')]:
            click(control)
            slider=page.locator('#lineStep');slider.fill(slider.get_attribute('max'))
            assert verdict in page.locator('#lineBoard').inner_text()
            click('backAnalysis')
        click('backReplay');assert storage()==accepted
        (root/'demo'/'missed-cue.json').write_text(json.dumps(accepted['game'],indent=2)+'\n')
        print('Reviewed first missed win: recorded B2–B3 leads to a house win, alternate to a player win. The active sheet stayed identical.')
    page.locator('#file').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':b'{"broken":true}'})
    page.wait_for_function("document.querySelector('#fileStatus').textContent.includes('Unknown')")
    assert storage()==accepted
    with page.expect_download() as dl:click('save')
    saved=json.loads(Path(dl.value.path()).read_text());assert saved==accepted['game']
    page.locator('#scrub').fill('0');click('resume')
    click('cancelRewind');assert storage()==accepted
    click('resume')
    with page.expect_download() as backup:click('exportBefore')
    assert json.loads(Path(backup.value.path()).read_text())==accepted['game']
    click('rewind')
    assert storage()['game']['moves']==[]
    click('replayBtn');page.locator('#file').set_input_files({'name':'good.json','mimeType':'application/json','buffer':json.dumps(saved).encode()})
    page.wait_for_function("document.querySelector('#fileStatus').textContent.includes('loaded')")
    assert storage()['game']==saved
    print('Reload, layered hints, rejected import, downloaded JSON, cancellable rewind with backup and restored import passed.')
    click('restart');click('replace')
    # Complete all six acts by following the UI's revealed position-by-position recommendation.
    for act in range(6):
        assert storage()['game']['act']==act
        for _ in range(24):
            if not page.locator('.socket:not(.off)').count():break
            click('hintBtn');click('math');click('reveal');click('commit')
            page.wait_for_function("document.querySelector('#turn').textContent!=='House is playing…'")
        assert page.locator('#turn').inner_text()=='You win'
        assert act in storage()['wins']
        if act<5:click('commit')
    assert storage()['wins']==list(range(6))
    complete=storage()['game']
    if version=='v3':
        (root/'demo'/'curtain-call.json').write_text(json.dumps(complete,indent=2)+'\n')
        page.screenshot(path=root/'evidence'/'v3-curtain-call.png',full_page=True)
    print('All six house acts won through public input; earned act marks persisted:',storage()['wins'])
    page.locator('#mode').select_option('duet')
    bulb(0,0).click();click('commit');assert page.locator('#turn').inner_text()=='Player 2’s turn'
    # Browser history persists through reopen independently of the current page object.
    page.close();page=ctx.new_page();page.goto(url);assert page.locator('#turn').inner_text()=='Player 2’s turn'
    mobile=browser.new_context(viewport={'width':360,'height':740},is_mobile=True,has_touch=True)
    touch=mobile.new_page();touch.goto(url);touch.locator('#mode').select_option('duet')
    touch.locator('[data-bank="2"][data-pos="5"]').tap();touch.locator('[data-bank="2"][data-pos="6"]').tap();touch.locator('#commit').tap()
    assert touch.locator('.socket.off').count()==2
    assert touch.evaluate('document.documentElement.scrollWidth === innerWidth')
    print('Two-person turns, reopen, 360 px touch pair C6–C7 and page fit passed.')
    assert errors==[],errors
    print('No uncaught browser errors.')
