"""Render an exported SVG at its native dimensions for visual review (optional)."""
import argparse
from pathlib import Path
from xml.etree.ElementTree import fromstring
from playwright.sync_api import sync_playwright


def capture(source, target, browser_path):
    markup = source.read_text(encoding='utf8')
    root = fromstring(markup)
    width, height = int(root.attrib['width']), int(root.attrib['height'])
    with sync_playwright() as play:
        browser = play.chromium.launch(executable_path=browser_path, args=['--no-sandbox','--disable-dev-shm-usage'])
        page = browser.new_page(viewport={'width':width,'height':height}, device_scale_factor=1)
        page.set_content('<!doctype html><meta charset="utf-8"><style>body{margin:0}svg{display:block}</style>'+markup)
        page.evaluate('document.fonts.ready')
        page.locator('svg').screenshot(path=target)
        print(f'{source} -> {target}, {width}x{height}, Chromium {browser.version}')
        browser.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('svg',type=Path)
    parser.add_argument('png',type=Path)
    parser.add_argument('--chromium',default='/usr/bin/chromium')
    args=parser.parse_args()
    capture(args.svg,args.png,args.chromium)
