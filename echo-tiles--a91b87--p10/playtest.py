"""Exercise the public UI using a predictable launch. Run with a local HTTP server."""
import argparse
from pathlib import Path
from playwright.sync_api import sync_playwright

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--url', default='http://127.0.0.1:8310')
    parser.add_argument('--output', type=Path, default=Path('evidence'))
    args = parser.parse_args()
    args.output.mkdir(exist_ok=True, parents=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
        page = browser.new_page(viewport={'width': 1360,'height': 900})
        errors=[]
        page.on('pageerror',lambda err: errors.append(str(err)))
        page.add_init_script('Math.random=()=>0')
        page.goto(args.url)
        page.get_by_text('6 possible locations',exact=True).wait_for()
        page.screenshot(path=args.output/'desktop.png')
        page.get_by_role('button', name='Field guide').click()
        page.keyboard.press('ArrowRight')
        assert page.locator('#energy').inner_text()=='17'
        page.get_by_role('button',name='Return to chart').click()
        page.locator('#audio').click()
        assert page.locator('#audio').inner_text()=='Sound on'
        page.keyboard.press('p')
        assert page.locator('#feedback').inner_text()=='Pulse returned. Position fixed at B2.'
        page.reload()
        assert page.locator('#energy').inner_text()=='16'
        assert page.locator('#audio').inner_text()=='Sound on'
        page.locator('#restart').click()
        page.locator('#cancel').click()
        assert page.locator('#pulses').inner_text()=='02'
        print('Desktop: guide isolates keys, pulse 0/3/2/0 fixes B2; reload/decline reset preserved turn 1.')
        for action in 'EEESSSESSEEEE':
            page.locator(f'button[data-dir="{action}"]').click()
        assert 'Exit reached at J7 in 14 turns.' in page.locator('#feedback').inner_text()
        assert page.locator('#costs').inner_text()=='13 walked · 1 pulse · 0 wall contacts'
        assert page.locator('#pulse').is_disabled()
        page.screenshot(path=args.output/'win.png')
        page.locator('#advance').click()
        page.keyboard.press('p')
        assert page.locator('#count').inner_text().lower()=='2 possible locations'
        page.set_viewport_size({'width':390,'height':844})
        page.screenshot(path=args.output/'mobile.png')
        assert not page.evaluate('document.documentElement.scrollWidth>window.innerWidth')
        print('Win: J7 in 14 turns. Next chamber pulse narrows eight sites to two. Mobile width 390, no overflow.')
        for _ in range(20):
            page.keyboard.press('ArrowUp')
        assert page.locator('#feedback').inner_text()=='Out of turns. Your position was B2.'
        assert page.locator('#costs').inner_text()=='0 walked · 1 pulse · 20 wall contacts'
        page.screenshot(path=args.output/'loss.png')
        page.locator('#advance').click()
        assert page.locator('#energy').inner_text()=='21'
        page.keyboard.press('p')
        page.locator('#restart').click()
        page.locator('#replace').click()
        assert page.locator('#log li').count()==1
        page.locator('.chapter').first.click()
        assert 'Exit reached' in page.locator('#feedback').inner_text()
        page.locator('.chapter').last.click()
        for _ in range(2):
            page.keyboard.press('p')
        assert page.locator('#pulse').is_disabled()
        page.keyboard.press('p')
        assert page.locator('#energy').inner_text()=='21'
        page.reload()
        assert page.locator('#pulses').inner_text()=='00'
        assert not errors,errors
        print('Loss: 0 turns at B2; replay and confirmed reset restored budgets. Chapter return restored win. Exhausted pulse is inert. No browser errors.')
        print('Chromium',browser.version)
        browser.close()
if __name__=='__main__':
    main()
