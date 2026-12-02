"""Run against the documented local server. Set CHROMIUM for a custom binary."""
from pathlib import Path
import os
from playwright.sync_api import sync_playwright
root = Path(__file__).resolve().parents[1]
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM","/usr/bin/chromium"),args=["--no-sandbox","--disable-dev-shm-usage"])
    for size in [(1280,850),(390,844)]:
        ctx=b.new_context(viewport={"width":size[0],"height":size[1]},has_touch=size[0]<400)
        page=ctx.new_page()
        failures=[]
        page.on('pageerror',lambda err:failures.append(str(err)))
        page.goto(os.environ.get('GAME_URL','http://127.0.0.1:7109'))
        def act(selector):
            node=page.locator(selector)
            node.tap() if size[0]<400 else node.click()
        def piece(s):
            act('[data-n="'+str('ABCDEF'.index(s[0])+(int(s[1])-1)*6)+'"]')
        page.wait_for_selector('#board .cell')
        assert len(page.locator('#board .cell').all())==36
        piece('D2')
        assert 'B3 × D2' in page.locator('#route').inner_text()
        page.screenshot(path=str(root/'evidence'/('mobile.png' if size[0]<400 else 'desktop.png')),full_page=True)
        assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
        act('#commit')
        assert '解题成功'==page.locator('#route').inner_text()
        page.reload()
        assert page.locator('#route').inner_text()=='解题成功'
        act('summary');act('#prev');assert '回放' in page.locator('#route').inner_text()
        act('#next');act('#commit');piece('E3');act('#commit')
        assert page.locator('#route').inner_text()=='解题成功'
        act('#commit');piece('D5');act('#commit')
        assert page.locator('#route').inner_text()=='解题成功'
        act('#commit');piece('A5');piece('A4');act('#commit')
        page.wait_for_function("document.getElementById('stepCount').textContent==='2 手'")
        act('[data-mode="local"]');piece('A5');piece('A4');act('#commit')
        act('#agree');act('#yes')
        assert page.locator('#route').inner_text()=='和局'
        act('#restart');act('#yes')
        assert page.locator('#stepCount').inner_text()=='0 手'
        act('#help');assert page.locator('#rules').is_visible();act('#closeHelp')
        page.locator('[data-n="24"]').focus()
        page.keyboard.press('ArrowUp');page.keyboard.press('ArrowDown');page.keyboard.press('Enter')
        assert page.locator('#route').inner_text()=='A5 → ?'
        assert not failures,failures
        print(f'{size}: 3 studies, alternative modes, human/computer turns, agreement, replay, restart, reload, keyboard, horizontal-fit and zero page errors')
        ctx.close()
    b.close()
