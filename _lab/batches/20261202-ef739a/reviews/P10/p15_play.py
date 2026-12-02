"""Exercise the visible Terrace Herd board from its documented HTTP entry."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import sys
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread

src = Path(sys.argv[1]).resolve()
handler = partial(SimpleHTTPRequestHandler, directory=str(src))
with ThreadingHTTPServer(('127.0.0.1', 0), handler) as server, sync_playwright() as pw:
    Thread(target=server.serve_forever, daemon=True).start()
    browser = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
    for width, height in ((1280, 860), (390, 844)):
        phone = width < 500
        page = browser.new_page(viewport={'width': width, 'height': height},
                                is_mobile=phone, has_touch=phone)
        errors = []
        page.on('pageerror', lambda exc: errors.append(str(exc)))
        page.goto(f'http://127.0.0.1:{server.server_port}/')
        def go(locator):
            if phone:
                locator.tap()
            else:
                locator.click()
        def action(name):
            go(page.get_by_role('button', name=name, exact=True))
        def point(coord):
            return page.locator('button.point[aria-label^="' + coord + ' "]')
        def label(selector):
            return page.locator(selector).inner_text()
        action('玩法')
        assert '直线跳过' in label('#dialog-content')
        action('关闭窗口')
        go(point('A5'))
        assert '空交点' in label('#instruction') and '第 0 手' in label('#board-state')
        go(point('C3'))
        page.wait_for_function("document.querySelector('#board-state').innerText.includes('第 2 手')")
        assert label('#reserve') == '19 / 20'
        action('更换棋局')
        page.get_by_role('combobox', name='棋局').select_option(label='残局一 · 断径')
        action('开始此局')
        before = label('#taken')
        print(width, 'study first instruction:', label('#instruction'))
        go(point('A2'))
        jumps = page.locator('button[aria-label$=" 可跳吃"]').all_text_contents()
        assert jumps and '可跳吃' in point('A4').get_attribute('aria-label')
        go(point('E5'))
        assert '第 0 手' in label('#board-state')
        # Clicking an enemy piece or an invalid destination should not change the record.
        assert label('#taken') == before
        if '可跳吃' not in point('A4').get_attribute('aria-label'):
            go(point('A2'))
        go(point('A4'))
        assert label('#who') == '山虎胜' and label('#taken') == '5 / 5'
        print(width, label('#latest'), label('#who'), label('#taken'), 'highlighted jumps', len(jumps))
        go(page.locator('#replay'))
        print(width, 'focus after opening replay:', page.evaluate('document.activeElement.id || document.activeElement.tagName'))
        action('上一手')
        assert label('#taken') == '4 / 5' and '残局起始位置' in label('#latest')
        go(point('A4'))
        assert label('#ply-number') == '0 / 1'
        action('下一手')
        assert label('#taken') == '5 / 5'
        action('返回棋局')
        page.reload()
        assert label('#who') == '山虎胜'
        assert page.locator('html').evaluate('(e) => e.scrollWidth <= window.innerWidth')
        print(width, 'replay 1→0→1, reload and horizontal fit passed', 'page errors', errors)
        assert not errors
        page.close()
    browser.close()
    server.shutdown()
