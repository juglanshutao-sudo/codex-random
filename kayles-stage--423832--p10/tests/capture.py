from pathlib import Path
import sys
from serve import site
from playwright.sync_api import sync_playwright
root = Path(__file__).resolve().parents[1]
stage = sys.argv[1] if len(sys.argv)>1 else 'v1'
with site(root) as url, sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
    for name, dims in [('desktop',(1280,800)),('mobile',(390,844))]:
        ctx=browser.new_context(viewport={'width':dims[0],'height':dims[1]},is_mobile=name=='mobile',has_touch=name=='mobile',reduced_motion='reduce')
        page=ctx.new_page()
        page.goto(url)
        page.wait_for_selector('.socket')
        page.screenshot(path=root/'evidence'/f'{stage}-{name}.png',full_page=True)
        print(name, page.title(), 'visible lamps',page.locator('.socket:not(.off)').count(), 'horizontal overflow',page.evaluate('document.documentElement.scrollWidth-innerWidth'))
        if stage != 'v1' and name == 'mobile':
            for pos in (2,3):
                page.locator(f'[data-bank="2"][data-pos="{pos}"]').tap()
            page.screenshot(path=root/'evidence'/f'{stage}-mobile-pair.png',full_page=True)
            print('Pair selected', page.locator('#prompt').inner_text(), 'dim enabled',page.locator('#commit').is_enabled())
        ctx.close()
