"""The AI must not move while an agreement or restart decision is pending."""
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
    page=browser.new_page()
    page.route('http://harbour.test/**',lambda r:r.fulfill(path=root/(r.request.url.split('harbour.test/',1)[1] or 'index.html')))
    page.goto('http://harbour.test/')
    page.locator('[data-mode=cpu]').click()
    def move(a,b):
        for n in [a,b]: page.locator(f'[data-n="{n}"]').click()
        page.locator('#commit').click()
    move(24,18)
    page.locator('#restart').click()
    page.wait_for_timeout(700)
    assert page.locator('#stepCount').inner_text()=='1 手'
    page.keyboard.press('Escape')
    page.wait_for_function("document.getElementById('stepCount').textContent==='2 手'")
    move(18,12)
    page.locator('#agree').click()
    frozen=(page.locator('#score').inner_text(),page.locator('#stepCount').inner_text())
    page.wait_for_timeout(700)
    assert frozen==(page.locator('#score').inner_text(),page.locator('#stepCount').inner_text())
    page.locator('#yes').click()
    page.wait_for_timeout(600)
    assert page.locator('#stepCount').inner_text()=='3 手'
    print('Escape resumes exactly one CPU reply; agreement held fixed at',frozen,'and settled as',page.locator('#route').inner_text())
    browser.close()
