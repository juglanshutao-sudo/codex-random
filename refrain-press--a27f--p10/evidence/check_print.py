"""Optional proof of print layout. Requires Chromium, Playwright and PyMuPDF."""
import argparse
from pathlib import Path

import fitz
from playwright.sync_api import sync_playwright

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('html',type=Path)
parser.add_argument('pdf',type=Path)
args=parser.parse_args()
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
    page=browser.new_page(viewport={'width':1000,'height':1100})
    page.set_content(args.html.read_text(encoding='utf-8'))
    poems=page.locator('.stanza')
    for i,node in enumerate(poems.all(),1):
        geom=node.evaluate('el => [el.offsetHeight, parseFloat(getComputedStyle(el).lineHeight)]')
        lines=node.inner_text().splitlines()
        print(f'stanza {i}: {len(lines)} logical rows; height {geom[0]}px / line {geom[1]}px')
        assert len(lines)==4 and abs(geom[0]/geom[1]-4)<0.05, (geom,lines)
    expected=page.locator('main').inner_text().splitlines()
    page.pdf(path=str(args.pdf),format='A4',print_background=True)
    browser.close()
with fitz.open(args.pdf) as doc:
    page=doc[0]
    actual=page.get_text().splitlines()
    print(f'{len(doc)} page(s), size {page.rect.width:.1f} × {page.rect.height:.1f} pt, {len(actual)} text lines')
    assert len(doc)==1 and 594<page.rect.width<597 and 840<page.rect.height<844
    assert [s.strip() for s in actual if s.strip()]==[s.strip() for s in expected if s.strip()]
