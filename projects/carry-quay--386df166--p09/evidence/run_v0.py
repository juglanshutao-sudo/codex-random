from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parent
import sys
sys.path.insert(0,str(root.parent/'tests'))
from browser_host import host
with host() as url, sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    for name,width,height in [('desktop',1280,820),('narrow',390,844)]:
        page=browser.new_page(viewport={'width':width,'height':height})
        page.goto(url+'/evidence/v0.html')
        page.locator('select').select_option('2')
        page.locator('#board button').first.click()
        assert page.locator('#board button').nth(2).is_disabled()
        page.screenshot(path=root/f'v0-{name}.png')
        while '结算' not in page.locator('#status').inner_text():
            page.locator('#board button:not(:disabled)').last.click()
        print(name,page.locator('#status').inner_text(),page.locator('li').count(),'moves')
        page.locator('#reset').click()
        assert page.locator('li').count()==0
        page.close()
    browser.close()
