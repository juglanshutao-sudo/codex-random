from pathlib import Path
import sys
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/'tests'))
from browser_host import host

def run(page,name,url):
    errors=[]
    page.on('pageerror',lambda err:errors.append(str(err)))
    page.goto(url)
    page.evaluate('document.fonts.ready')
    page.screenshot(path=root/f'v1-{name}.png',full_page=True)
    page.locator('#rules').click()
    assert '串' in page.locator('body').inner_text() and page.locator('dialog').is_visible()
    page.locator('#gotIt').click()
    page.locator('#newGame').click()
    page.locator('#mode').select_option('local')
    page.locator('#opening').select_option('2')
    page.locator('#start').click()
    page.locator('[data-wheel="2"]').click()
    page.locator('#seal').select_option('2')
    page.locator('#commit').click()
    assert page.locator('[data-wheel="2"]').is_disabled()
    page.reload()
    assert page.locator('[data-wheel="2"]').is_disabled()
    while '已清仓' not in page.locator('#turn').inner_text():
        page.locator('.wheel:enabled').first.click()
        page.locator('#commit').click()
    assert '获胜' in page.locator('#preview').inner_text() or '平局' in page.locator('#preview').inner_text()
    print(name,'local',page.locator('#preview').inner_text(),page.locator('#count').inner_text())
    page.screenshot(path=root/f'v1-{name}-end.png',full_page=True)
    page.locator('#commit').click()
    page.locator('#mode').select_option('cpu')
    page.locator('#opening').select_option('0')
    page.locator('#start').click()
    while '已清仓' not in page.locator('#turn').inner_text():
        if page.locator('#commit').is_enabled():
            page.locator('.wheel:enabled').last.click()
            page.locator('#commit').click()
        page.wait_for_timeout(920)
    print(name,'cpu',page.locator('#preview').inner_text(),page.locator('#count').inner_text())
    assert len(errors)==0
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
with host() as url, sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    for name,width,height in [('desktop',1280,840),('narrow',390,844)]:
        page=browser.new_page(viewport={'width':width,'height':height})
        run(page,name,url)
        page.close()
    browser.close()
