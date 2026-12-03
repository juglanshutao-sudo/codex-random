"""Run against the documented local server. Set CHROMIUM for a custom binary."""
from pathlib import Path
import os
import json
from playwright.sync_api import sync_playwright
root = Path(__file__).resolve().parents[1]
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM","/usr/bin/chromium"),args=["--no-sandbox","--disable-dev-shm-usage"])
    for size in [(1280,850),(390,844),(320,740)]:
        ctx=b.new_context(viewport={"width":size[0],"height":size[1]},has_touch=size[0]<400)
        page=ctx.new_page()
        failures=[]
        page.on('pageerror',lambda err:failures.append(str(err)))
        address=os.environ.get('GAME_URL','http://harbour.test/')
        if 'GAME_URL' not in os.environ:
            def offline(route):
                path=route.request.url.split('harbour.test/',1)[1] or 'index.html'
                route.fulfill(path=root/path)
            ctx.route('http://harbour.test/**',offline)
        page.goto(address)
        def act(selector):
            node=page.locator(selector)
            node.tap() if size[0]<400 else node.click()
        def piece(s):
            act('[data-n="'+str('ABCDEF'.index(s[0])+(int(s[1])-1)*6)+'"]')
        page.wait_for_selector('#board .cell')
        assert len(page.locator('#board .cell').all())==36
        piece('D2')
        assert 'B3 × D2' in page.locator('#route').inner_text()
        if size[0]<400:
            page.evaluate('window.scrollTo(0,0)')
            assert page.locator('#commit').evaluate('(el)=>el.getBoundingClientRect().bottom<=window.innerHeight')
        if size[0]!=320:
            page.screenshot(path=str(root/'evidence'/('mobile.png' if size[0]<400 else 'desktop.png')),full_page=True)
        if size[0]<400:
            assert page.locator('#instructions').bounding_box()['y'] < page.locator('#board').bounding_box()['y']
        assert page.locator('.bearing').count()>0 and page.locator('.landmark').count()==1
        act('#options button:nth-child(2)')
        assert '先经 C3' in page.locator('#options button[aria-pressed=true]').inner_text()
        act('#commit');assert '尚未满足' in page.locator('#message').inner_text()
        act('#options button:first-child');act('#learn');act('#legNext')
        assert '绕内环' in page.locator('#legText').inner_text()
        assert page.locator('.legPath').is_visible()
        if size[0]==1280:page.screenshot(path=str(root/'evidence'/'route-reading.png'),full_page=True)
        act('#legPrev');act('#learn')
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
        # A fresh browser context reads the actual downloaded file from another context.
        act('[data-mode="study"]')
        with page.expect_download() as event: act('#export')
        data=Path(event.value.path()).read_bytes()
        sample=json.loads(data);assert sample['origin'] and len(sample['game']['history'])==1
        if size[0]==1280:(root/'evidence'/'double-bend.json').write_bytes(data)
        other=b.new_context()
        if 'GAME_URL' not in os.environ:other.route('http://harbour.test/**',offline)
        dest=other.new_page();dest.goto(address);dest.locator('#import').click()
        dest.locator('#file').set_input_files({'name':'damaged.json','mimeType':'application/json','buffer':b'{}'})
        dest.wait_for_function("document.getElementById('importReport').textContent.length>0")
        assert dest.locator('#takeGame').is_disabled()
        dest.locator('#file').set_input_files({'name':'game.json','mimeType':'application/json','buffer':data})
        dest.wait_for_function("!document.getElementById('takeGame').disabled")
        dest.locator('#takeGame').click()
        assert dest.locator('#route').inner_text()=='解题成功'
        assert dest.locator('#title').inner_text()=='双弯入港'
        dest.reload();assert dest.locator('#stepCount').inner_text()=='1 手'
        other.close();assert not failures,failures
        print(f'{size}: 3 studies, alternative modes, human/computer turns, agreement, replay, restart, reload, keyboard, horizontal-fit, route segments, cross-context import/export + invalid file, zero page errors')
        ctx.close()
    b.close()
