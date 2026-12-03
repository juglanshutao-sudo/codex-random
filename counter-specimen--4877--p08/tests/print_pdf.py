"""Print local fixture with actual Chromium list markers (playwright + installed chromium)."""
import argparse
from pathlib import Path
import shutil
from playwright.sync_api import sync_playwright

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('html', type=Path)
    parser.add_argument('pdf', type=Path)
    args = parser.parse_args()
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=shutil.which('chromium'), args=['--disable-dev-shm-usage'])
        page = browser.new_page()
        page.set_content(args.html.read_text(encoding='utf-8'), wait_until='load', timeout=20000)
        page.pdf(path=args.pdf, prefer_css_page_size=True, print_background=True)
        print('Chromium', browser.version, args.pdf)
        browser.close()
