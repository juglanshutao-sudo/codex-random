"""Exercise branch selection, archive replay, map reading and two complete games."""
import json, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
base=Path(__file__).resolve().parent
url=sys.argv[1] if len(sys.argv)>1 else 'http://127.0.0.1:4443'
out=Path(sys.argv[2]) if len(sys.argv)>2 else base/'evidence/v3'
out.mkdir(exist_ok=True,parents=True)
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
    for mobile in (False,True):
        label='mobile' if mobile else 'desktop'
        ctx=browser.new_context(viewport={'width':390 if mobile else 1366,'height':844 if mobile else 920},is_mobile=mobile,has_touch=mobile)
        page=ctx.new_page();errors=[]
        page.on('pageerror',lambda err: errors.append(str(err)))
        page.goto(url)
        def click(sel):
            loc=page.locator(sel)
            loc.tap() if mobile else loc.click()
        def cmd(c):click(f'[data-c="{c}"]')
        def snap(name):page.screenshot(path=out/f'{label}-{name}.png')
        def text(sel):return page.locator(sel).inner_text()
        def progress():return page.locator('.team').all_inner_texts()
        def replay(source):
            click('#reviewBtn');page.locator('#sourceSel').select_option(source)
            rec={'summary':page.locator('#dialogBody p').first.inner_text(),'steps':text('.steps')}
            click('#closeDialog')
            return rec
        def save():return page.evaluate("JSON.parse(localStorage.getItem('crossing-stakes.v1'))")
        click('#practice');click('#startPractice')
        gate=text('.preview')
        assert '脊 0 / 溪 2' in gate and '脊 0 / 溪 3' in gate,gate
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        snap('crossing')
        suffix=['roll','pick:0','roll','pick:1','roll','pick:1','roll']
        cmd('anchor:0')
        for c in suffix:cmd(c)
        cascade=text('#play .readout:first-of-type')
        assert '跌过 3 号交点，牵动脊线退 2 格' in cascade,cascade
        branches=[{'commands':save(),'positions':progress(),'reason':cascade}]
        page.evaluate('window.scrollTo(0,0)');snap('cascade')
        click('#reviewBtn')
        for _ in range(8):click('#prev')
        assert '步骤 8 / 16' in text('.steps')
        click('#fork');cmd('anchor:1')
        for c in suffix:cmd(c)
        intercepted=text('#play .readout:first-of-type')
        assert '溪线 5 → 3（3 格锚截停）' in intercepted and '牵动' not in intercepted,intercepted
        branches.append({'commands':save(),'positions':progress(),'reason':intercepted})
        page.reload()
        old=replay('previous');new=replay('current')
        assert '脊线 2 → 0' in old['summary'] and '溪线 5 → 3' in new['summary']
        click('#zoomMap');pan=page.locator('.zoomBoard')
        assert pan.evaluate('(el)=>{el.scrollLeft=150;return el.scrollLeft>0}')
        click('#closeDialog')
        def start(seed):
            click('#resetBtn');page.locator('#seedIn').fill(seed);click('#seedGo')
        start('024')
        victory=json.loads((base/'examples/win.json').read_text())
        for c in victory['commands']:cmd(c)
        assert '双峰会师' in text('#play h3')
        win={'record':save(),'positions':progress(),'title':text('#play h3')}
        start('mountain-review')
        done=[]
        for _ in range(60):
            if page.locator('#sameAgain').is_visible():break
            options=page.locator('button.option:enabled')
            if options.count():c=options.first.get_attribute('data-c')
            elif page.locator('[data-c="anchor:1"]').is_visible():c='anchor:1'
            elif page.locator('[data-c="bank"]').is_visible():c='bank'
            else:c='next'
            cmd(c);done.append(c)
        assert '未能会师' in text('#play h3') and len(done)==17
        positions=progress()
        assert '3 / 9' in positions[0] and '6 / 9' in positions[1], positions
        defeat={'record':save(),'positions':positions,'title':text('#play h3')}
        real_games={'first':win,'second':defeat}
        click('#reviewBtn');page.locator('#sourceSel').select_option('previous')
        record=page.locator('.reviewmap svg').get_attribute('aria-label')
        assert '脊线 9 格，溪线 9 格' in record
        page.locator('#sourceSel').select_option('current')
        assert '脊线 3 格，溪线 6 格' in page.locator('.reviewmap svg').get_attribute('aria-label')
        click('#prev');click('#nextFrame');assert '未能会师' in text('.runOutcome');snap('second-replay')
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth') and not errors
        result={'viewport':page.viewport_size,'simulated_touch':mobile,'branch_forecast':gate,'branches':branches,'archived_branch':old,'active_branch':new,'actual_games':real_games,'first_game_replayed':record,'errors':errors}
        (out/f'{label}.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
        ctx.close()
    browser.close()
