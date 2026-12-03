"""Smoke-test the exported HTML at bench and phone widths; write optional screenshots."""
import argparse
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--screenshots',type=Path)
p.add_argument('--chromium',default='/usr/bin/chromium')
args=p.parse_args()
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=args.chromium,headless=True,args=['--no-sandbox'])
    for name,width,height in [('desktop',1280,900),('narrow',390,844)]:
        page=browser.new_page(viewport=dict(width=width,height=height))
        page.set_content((ROOT/'evidence/demo/published/report.html').read_text(encoding='utf-8'))
        assert page.locator('svg').count()==2
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        target=page.locator('summary').first
        target.focus()
        page.keyboard.press('Enter')
        assert page.locator('details').first.get_attribute('open') is not None
        page.evaluate("document.querySelectorAll('h2')[1].scrollIntoView()")
        if args.screenshots:
            args.screenshots.mkdir(exist_ok=True,parents=True)
            page.screenshot(path=args.screenshots/f'{name}.png')
        print(f'{name} {width}×{height}: 2 条 SVG、无横向溢出、键盘可展开明细')
        page.close()
    browser.close()
