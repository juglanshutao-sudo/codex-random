from pathlib import Path
from playwright.sync_api import sync_playwright
d=Path(__file__).resolve().parent
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    def make(mobile):
        return browser.new_page(viewport={'width':390 if mobile else 1320,'height':844 if mobile else 850}, is_mobile=mobile,has_touch=mobile)
    p=make(False); m=make(True)
    for page,name in [(p,'desktop'),(m,'mobile')]:
        page.goto('http://127.0.0.1:12816/')
        page.screenshot(path=d/'results'/f'{name}-opening.png')
    p.locator('#new').click(); p.locator('#new-seed').fill('42'); p.locator('#start').click()
    p.keyboard.type('1122'); p.keyboard.press('Enter'); p.keyboard.type('56')
    print('own',p.locator('#seed').inner_text(),p.locator('#rounds').inner_text(),p.locator('#sockets .bead').all_text_contents())
    for i in range(2):
        with p.expect_file_chooser() as f: p.locator('#import').click()
        f.value.set_files(d/'site/fixtures/opening-night.json')
        p.locator('#next').wait_for(); p.locator('#next').focus(); p.keyboard.press('Enter')
        print('imported',p.locator('#dialog-content > p').nth(1).inner_text(),p.locator('.analysis-box strong').inner_text())
        print('next-focused',p.evaluate("document.activeElement.tagName+'#'+document.activeElement.id"))
        p.keyboard.press('Enter')
        print('enter-again',p.locator('.analysis-box strong').inner_text())
        p.keyboard.press('Tab')
        print('tab-after',p.evaluate("document.activeElement.tagName+'#'+document.activeElement.id"))
        if i==0: p.locator('#modal').screenshot(path=d/'results'/'imported-step.png')
        p.keyboard.press('Escape')
        p.locator('#replay').click()
        print('reopen',p.locator('#dialog-content > p').nth(1).inner_text(),p.locator('.analysis-box strong').inner_text())
        p.keyboard.press('Escape')
    print('archive controls',p.locator('.archive button').all_text_contents())
    print('post',p.locator('#seed').inner_text(),p.locator('#rounds').inner_text(),p.locator('#sockets .bead').all_text_contents())
    browser.close()
