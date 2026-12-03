"""Render and navigate the word-A example collation on two viewports."""
from pathlib import Path
import shutil
import sys
from playwright.sync_api import sync_playwright
source, out = Path(sys.argv[1]), Path(sys.argv[2])
out.mkdir(exist_ok=True,parents=True)
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
    for label,width,height in [('desktop',1120,900),('mobile',390,844)]:
        p = b.new_page(viewport={'width':width,'height':height})
        p.set_content(source.read_text(encoding='utf-8'))
        p.evaluate('document.fonts.ready')
        assert p.locator('section').count()==9
        assert p.locator('section .issue').count()==3
        assert p.evaluate('document.documentElement.scrollWidth')==width
        link=p.get_by_role('link',name='IV.5',exact=True)
        link.focus()
        link.press('Enter')
        p.wait_for_function("location.hash === '#s-IV.5'")
        y=p.locator('[id="s-IV.5"]').bounding_box()['y']
        assert -1<=y<=2, y
        p.screenshot(path=out/(label+'.png'))
        print(label,width,height,'keyboard Enter → IV.5, section top',round(y),'; 9 linked rows, 3 issues.')
        p.close()
    b.close()
