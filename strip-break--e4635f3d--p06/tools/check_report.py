"""Exercise both report types at desktop and phone widths. Optionally retain screenshots."""
import argparse
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--screenshots',type=Path)
p.add_argument('--chromium',default='/usr/bin/chromium')
args=p.parse_args()
if args.screenshots:
    args.screenshots.mkdir(exist_ok=True,parents=True)

def capture(page,name):
    if args.screenshots:
        page.screenshot(path=args.screenshots/(name+'.png'))

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=args.chromium,headless=True,args=['--no-sandbox'])
    for size,width,height in [('desktop',1280,900),('narrow',390,844)]:
        for case,n in [('published',2),('mixed',3)]:
            page=browser.new_page(viewport=dict(width=width,height=height))
            page.set_content((ROOT/'evidence/demo'/case/'report.html').read_text(encoding='utf-8'))
            assert page.locator('svg').count()==n
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
            if case=='mixed':
                assert '可计算 2' in page.locator('header').inner_text()
                if size=='narrow':
                    capture(page,'mixed-summary')
            page.get_by_role('link',name='逐条复核').click()
            target=page.get_by_text('复核关键样点',exact=True).first
            target.focus()
            page.keyboard.press('Enter')
            assert page.locator('details').first.get_attribute('open') is not None
            if case=='published':
                assert '原始峰力缺测' in page.locator('#strip-Fig4-MD').inner_text()
                page.locator('#curves').evaluate('(el)=>el.scrollIntoView()')
                capture(page,size)
            else:
                card=page.locator('#strip-MD-01')
                for event in ['#4','首次峰','#7','人工断裂','#9','窗口外最高读数']:
                    assert event in card.inner_text()
                card.evaluate('(el)=>el.scrollIntoView()')
                capture(page,'mixed-'+size)
                zero=page.locator('#strip-MD-02')
                assert '所选区间载荷全零' in zero.inner_text() and '重测' in zero.inner_text()
                if size=='narrow':
                    zero.evaluate('(el)=>el.scrollIntoView()')
                    capture(page,'zero-narrow')
                page.get_by_role('link',name='重测清单').click()
                assert '载荷通道无响应' in page.locator('#retests + p').inner_text()
            print(f'{case} {size} {width}×{height}: {n} 条 SVG，无横向溢出，键盘样点表与章节链接通过')
            page.close()
    browser.close()
