"""Exercise lesson persistence through real, same-origin Chromium tabs."""
import asyncio
import json
import os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parents[1]
LESSONS = 'missing-six.lessons.v1'
MATCH = 'missing-six.match.v1'
# Each pair is the destination square and the correct answer on the actual quiz.
ANSWERS = [(7, 1), (12, 2), (5, 0)]


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


async def stored(page, key):
    return await page.evaluate('key => localStorage.getItem(key)', key)


async def badges(page):
    return await page.locator('[data-lesson]').evaluate_all("""buttons => buttons
        .filter(button => button.querySelector('small').textContent === '已解')
        .map(button => Number(button.dataset.lesson))""")


async def open_quiz(page, lesson):
    dest, answer = ANSWERS[lesson]
    await page.click(f'[data-lesson="{lesson}"]')
    await page.click(f'[data-pos="{dest}"]')
    return page.locator(f'[data-answer="{answer}"]')


async def solve(page, lesson):
    answer = await open_quiz(page, lesson)
    await answer.click()
    await page.locator('#nextLesson').wait_for()


async def two_tabs(browser, url, order, *, simultaneous=False, no_locks=False):
    async with await browser.new_context() as context:
        if no_locks:
            await context.add_init_script("Object.defineProperty(navigator, 'locks', {value: undefined})")
        a, b = await context.new_page(), await context.new_page()
        await a.goto(url)
        await a.click('#roll')
        await a.locator('.cell.target').first.click()
        await a.click('#roll')
        saved_match = await stored(a, MATCH)
        game = json.loads(saved_match)
        assert len(game['moves']) == 1 and game['pending'] in range(1, 7)
        board = await a.locator('#board .cell').evaluate_all("cells => cells.map(c => c.ariaLabel)")

        await b.goto(url)
        for page in (a, b):
            await page.click('#tab-learn')
            assert await badges(page) == []

        if simultaneous:
            answers = await asyncio.gather(open_quiz(a, order[0]), open_quiz(b, order[1]))
            await asyncio.gather(*(answer.click() for answer in answers))
            await asyncio.gather(*(p.locator('#nextLesson').wait_for() for p in (a, b)))
        else:
            await solve(a, order[0])
            assert json.loads(await stored(a, LESSONS)) == [order[0]]
            await solve(b, order[1])

        c = await context.new_page()
        await c.goto(url)
        await c.click('#tab-learn')
        saved, visible = json.loads(await stored(c, LESSONS)), await badges(c)
        print(f'{order=} {simultaneous=} {no_locks=}: saved={saved}, fresh tab={visible}', flush=True)
        assert sorted(saved) == visible == [0, 1]
        await solve(b, order[1])
        for page in (a, b, c):
            await page.reload()
            assert await stored(page, MATCH) == saved_match
            assert await page.locator('#board .cell').evaluate_all("cells => cells.map(c => c.ariaLabel)") == board
            await page.click('#tab-learn')
            assert await badges(page) == [0, 1]
            assert sorted(json.loads(await stored(page, LESSONS))) == [0, 1]


async def invalid_save(browser, url, raw, previous):
    async with await browser.new_context() as context:
        page = await context.new_page()
        await page.goto(url)
        await page.click('#roll')
        saved_match = await stored(page, MATCH)
        await page.evaluate('args => localStorage.setItem(...args)', [LESSONS, raw])
        await page.reload()
        await page.click('#tab-learn')
        assert await badges(page) == previous
        await solve(page, 0)
        await solve(page, 0)
        await page.reload()
        await page.click('#tab-learn')
        expected = sorted({0, *previous})
        assert await badges(page) == expected
        assert sorted(json.loads(await stored(page, LESSONS))) == expected
        assert await stored(page, MATCH) == saved_match
        print(f'initial {raw!r}: repeated lesson saved {expected}; match preserved')


async def run(url):
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(executable_path=os.environ.get('CHROMIUM', '/usr/bin/chromium'),
                                           args=['--no-sandbox'])
        print('Chromium', browser.version, flush=True)
        for order in [(0, 1), (1, 0)]:
            await two_tabs(browser, url, order)
        await two_tabs(browser, url, (0, 1), simultaneous=True)
        await two_tabs(browser, url, (1, 0), no_locks=True)
        for raw, previous in [('not JSON', []), ('{"0":true}', []),
                              ('[2,2,-1,3,0.5,"1",null,true]', [2])]:
            await invalid_save(browser, url, raw, previous)
        await browser.close()


if __name__ == '__main__':
    with ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT))) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            asyncio.run(run(f'http://127.0.0.1:{server.server_port}/'))
        finally:
            server.shutdown()
