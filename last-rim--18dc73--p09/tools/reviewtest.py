"""Regression playthrough for G1 and G2, using the public browser controls."""
import argparse,json,shutil,threading
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
from playtest import Quiet, ROOT

def choose(page,coord,directions):
    page.locator(f'[data-coord="{coord}"]').click()
    for d in directions:
        page.locator(f'[data-dir="{d}"]').click()
    page.locator('#commit').click()
    page.wait_for_function("!document.querySelector('#desk').innerText.includes('电脑正在读盘')")

def marks(page):
    return [node.get_attribute('data-coord') for node in page.locator('.review-flip').all()]

def main(out):
    out.mkdir(parents=True,exist_ok=True)
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=ROOT))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    results=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
        for guess,expected in [([2],'东南、南 / 无'),([0,2],'东南、南 / 北'),([2,3,4],'无 / 无')]:
            context=browser.new_context(viewport={'width':1280,'height':900})
            page=context.new_page()
            page.goto(f'http://127.0.0.1:{server.server_port}/')
            page.evaluate("localStorage.setItem('last-rim.study.v1','broken')")
            page.reload()
            initial=page.locator('#storageNotice').inner_text()
            assert '无法读取' in initial
            choose(page,'A1',guess)
            feedback=page.locator('#feedback').inner_text()
            assert '上手 A1' in feedback and ('预测命中' if len(guess)==3 else '实际') in feedback
            page.reload()
            page.locator('[data-ply="0"]').click()
            assert page.locator('[data-errors]').inner_text()==expected
            assert set(marks(page))=={'B1','C1','D1','B2','A2','A3','A4','A5'}
            assert all('本手翻子' in item.get_attribute('aria-label') for item in page.locator('.review-flip').all())
            assert page.locator('#desk').get_attribute('aria-live')=='polite'
            before=page.locator('#whiteScore').inner_text()
            page.locator('#showAfter').click()
            assert len(marks(page))==8 and int(page.locator('#whiteScore').inner_text())==int(before)+9
            page.locator('#showBefore').click()
            assert int(page.locator('#whiteScore').inner_text())==int(before)
            if guess==[2]:
                page.screenshot(path=out/'review-A1.png',full_page=True)
            results.append({'guessed':guess,'initialNotice':initial,'followingFeedback':feedback,
                           'restored':page.locator('[data-guess]').inner_text(),'missingExtra':expected,'flipSquares':marks(page)})
            context.close()
        browser.close()
    server.shutdown()
    print(json.dumps(results,ensure_ascii=False))
    (out/'review-feedback.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n')
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',type=Path,required=True)
    main(parser.parse_args().out)
