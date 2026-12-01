"""Run with Python Playwright, system Chromium, and the local static server."""
from pathlib import Path
import os, json
from playwright.sync_api import sync_playwright
target = Path(__file__).resolve().parents[1] / 'evidence'
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.getenv('CHROMIUM', '/usr/bin/chromium'),args=['--no-sandbox'])
    for mobile in (False, True):
        page=browser.new_page(viewport={'width':390 if mobile else 1280,'height':844 if mobile else 900},has_touch=mobile)
        failures=[]
        page.on('pageerror',lambda e:failures.append(str(e)))
        page.goto(os.getenv('TABLE_URL','http://127.0.0.1:8419'))
        state=lambda:page.evaluate("JSON.parse(localStorage.getItem('bearoff.club.match.v1'))")
        page.locator('#board .legal').first.wait_for()
        page.screenshot(path=str(target/('mobile.png' if mobile else 'desktop.png')),full_page=True)
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        if mobile:
            page.locator('#board .legal').first.tap()
            page.locator('#options button').first.tap()
        else:
            page.locator('#hint').click()
            assert 'Suggested route' in page.locator('#advice').inner_text()
            page.locator('#board .legal').first.focus()
            page.keyboard.press('Enter')
            page.keyboard.press('Enter')
        before=state()
        page.reload()
        assert before==state() and len(before['g']['history'])==3
        page.locator('#rules').click()
        assert page.locator('#modal').is_visible()
        page.keyboard.press('Escape')
        if not mobile:
            for _ in range(250):
                if state()['g']['winner'] is not None: break
                if page.locator('#action').is_visible():page.locator('#action').click()
                else:
                    page.locator('#board .legal').first.click()
                    page.locator('#options button').first.click()
            finished=state()
            assert finished['g']['winner'] is not None and sum(finished['score'])==1
            (target/'sample-game.json').write_text(json.dumps(finished['g'],separators=(',',':'))+'\n')
            page.locator('#action').click()
            assert state()['g']['round']==2 and state()['g']['turn']==1
            page.locator('#replay').click()
            page.locator('#gameChoice').select_option('0')
            page.locator('#next').click()
            assert page.locator('#pager').inner_text().startswith('2 / ')
            page.screenshot(path=str(target/'replay.png'))
        assert not failures
        print('Touch move + persistence verified' if mobile else 'Keyboard move, hints, win, next game, archive replay and persistence verified')
        page.close()
    browser.close()
