"""Run against a static server. Requires Playwright and desktop Chromium."""
import os, re, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
url = sys.argv[1] if len(sys.argv)>1 else 'http://127.0.0.1:8755/'
stage = sys.argv[2] if len(sys.argv)>2 else 'v1'
out=Path(__file__).resolve().parents[1]/'evidence'
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox','--disable-dev-shm-usage'])
    page=browser.new_page(viewport={'width':1280,'height':820}, device_scale_factor=1)
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto(url,wait_until='networkidle')
    page.screenshot(path=out/f'{stage}-desktop.png')
    assert page.locator('.bell').count()==3
    page.get_by_role('button', name='Groves').click()
    assert page.locator('.choose-grove:disabled').count()==5
    page.get_by_role('button', name='Close dialog').click()
    page.get_by_role('button', name='Field guide').click()
    assert page.locator('dialog').is_visible()
    page.keyboard.press('Escape')
    page.locator('.slot').nth(5).click()
    assert 'after the last beat' in page.locator('#message').inner_text()
    page.keyboard.press('2');page.locator('.slot').nth(0).click()
    page.get_by_role('button', name='Hint',exact=True).click()
    assert 'Clear Birch on beat 1' in page.locator('#message').inner_text()
    page.locator('.slot').first.focus();page.keyboard.press('Delete')
    page.get_by_role('button',name='Undo',exact=True).click()
    assert page.locator('.slot').first.get_attribute('data-bell')=='1'
    page.locator('.slot').first.focus();page.keyboard.press('Delete')
    page.keyboard.press('1');page.locator('.slot').first.focus();page.keyboard.press('Enter');page.keyboard.press('ArrowRight')
    assert page.evaluate('document.activeElement.dataset.t')=='1'
    page.keyboard.press('Enter')
    assert '3 beats between' in page.locator('#message').inner_text()
    page.get_by_role('button',name='Sound off').click()
    page.reload(wait_until='networkidle')
    assert page.locator('.slot').first.get_attribute('data-bell')=='0'
    assert page.locator('#sound').inner_text()=='Sound on'
    page.locator('#play').click()
    assert page.locator('.playing-beat').count()>0
    page.wait_for_function("document.querySelector('#play').textContent.includes('Play score')")
    for stage_num in range(6):
        for _ in range(16):
            if page.locator('.next').count():break
            page.locator('#hint').click()
            msg=page.locator('#message').inner_text()
            m=re.search(r'Place (Alder|Birch|Cedar) on beat (\d+)',msg)
            assert m,msg
            bell,beat=m.groups()
            page.locator('.bell').nth(['Alder','Birch','Cedar'].index(bell)).click()
            page.locator('.slot').nth(int(beat)-1).click()
        assert page.locator('.next').count()
        if stage_num<5:page.locator('.next').click()
    page.reload(wait_until='networkidle')
    assert 'All six groves complete' in page.locator('#message').inner_text()
    page.screenshot(path=out/f'{stage}-complete.png')
    page.locator('.next').click()
    assert page.locator('.choose-grove:disabled').count()==0
    mobile=browser.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,reduced_motion='reduce',device_scale_factor=1)
    mobile.goto(url,wait_until='networkidle')
    mobile.screenshot(path=out/f'{stage}-mobile.png')
    mobile.locator('.bell').nth(1).tap()
    mobile.locator('.slot').nth(3).tap()
    assert mobile.locator('.slot').nth(3).get_attribute('data-bell')=='1'
    assert mobile.evaluate('document.documentElement.scrollWidth<=innerWidth')
    assert not errors,errors
    print('Chromium '+browser.version+'; 1280×820 and 390×844. Six groves completed, locked/unlocked progression, visual replay, audio toggle, keyboard, touch, cooldown/tail rejection, exact correction, undo, saved draft/win and reduced-motion layout passed. No uncaught page errors.')
    browser.close()
