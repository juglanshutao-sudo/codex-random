"""Render either published sheet using system Chromium and Python Playwright."""
import argparse
from pathlib import Path
from playwright.sync_api import sync_playwright

parser = argparse.ArgumentParser()
parser.add_argument('--handoff',action='store_true')
args = parser.parse_args()
root = Path(__file__).resolve().parents[1]
stem = 'closed-amendments' if args.handoff else 'dresser-sheets'
phone = 'handoff-phone' if args.handoff else 'phone'
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/chromium',args=[
        '--no-sandbox','--no-zygote','--single-process','--disable-gpu','--disable-dev-shm-usage',
        '--disable-crashpad-for-testing','--disable-background-networking'],timeout=12000)
    page = b.new_page(viewport={'width':390,'height':844})
    page.set_default_timeout(12000)
    page.set_content((root/f'demo/{stem}.html').read_text(),wait_until='load')
    assert page.evaluate('document.documentElement.scrollWidth')==390
    print(page.title(), page.locator('article').count(), 'items, width 390', flush=True)
    page.screenshot(path=str(root/f'evidence/{phone}.png'),timeout=12000)
    page.pdf(path=str(root/f'demo/{stem}.pdf'),prefer_css_page_size=True,print_background=True)
    print('exported PDF',flush=True)
    b.close()
