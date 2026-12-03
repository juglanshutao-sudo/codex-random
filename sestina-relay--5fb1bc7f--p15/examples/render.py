"""Optional render proof. Usage: python examples/render.py EDITION_DIRECTORY OUTPUT_DIRECTORY"""
import argparse
import json
import platform
from importlib.metadata import version
from pathlib import Path
import shutil
from playwright.sync_api import sync_playwright
import fitz

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('edition', type=Path)
p.add_argument('output', type=Path)
p.add_argument('--check-sample', action='store_true', help='核对样例的两页分节与 39 行原文')
a = p.parse_args()
a.output.mkdir(exist_ok=True, parents=True)
with sync_playwright() as manager:
    browser = manager.chromium.launch(executable_path=shutil.which('chromium') or None,
                                      args=['--no-sandbox', '--disable-dev-shm-usage'])
    page = browser.new_page(viewport={'width': 1120, 'height': 900})
    page.set_content((a.edition/'reading.html').read_text(encoding='utf-8'))
    page.evaluate('document.fonts.ready')
    page.emulate_media(media='print')
    page.pdf(path=a.output/'reading.pdf', prefer_css_page_size=True, print_background=True)
    page.emulate_media(media='screen')
    page.screenshot(path=a.output/'reading-desktop.png')
    page.set_viewport_size({'width': 390, 'height': 844})
    page.screenshot(path=a.output/'reading-mobile.png')
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    print(f'Chromium {browser.version}; Playwright {version("playwright")}; Python {platform.python_version()}; PyMuPDF {version("pymupdf")}')
    browser.close()
with fitz.open(a.output/'reading.pdf') as doc:
    for i, pg in enumerate(doc, 1):
        pg.get_pixmap(matrix=fitz.Matrix(1.25, 1.25)).save(a.output/f'print-{i}.png')
        print(f'page {i}: {pg.rect.width:.2f} x {pg.rect.height:.2f} pt, {len(pg.get_text().splitlines())} extracted rows')
    if a.check_sample:
        assert len(doc) == 2
        rows = [p.get_text().splitlines() for p in doc]
        values = json.loads((a.edition/'baseline.json').read_text(encoding='utf-8'))['fields']
        poem = {k:v for k,v in values.items() if k[0] in ('I', 'V')}
        assert len(poem) == 39
        for k, line in poem.items():
            sheet = 0 if k.split('.')[0] in ('I', 'II', 'III') else 1
            assert rows[sheet].count(line) == 1, f'{k} 的 PDF 原文与印样有差异'
        print('39/39 original verse lines extracted verbatim on their expected PDF sheets.')
