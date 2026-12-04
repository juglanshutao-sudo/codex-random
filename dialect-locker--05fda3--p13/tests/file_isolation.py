"""Check case isolation in two same-origin Chromium tabs using only player controls."""
import argparse
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import expect, sync_playwright
from play import Quiet, ROOT


def case(page, name):
    page.locator(f'[data-file="{name}"]').click()


def pick(page, field, value):
    page.locator(f'[data-{field}="{value}"]').click()


def test_pair(browser, url, edit):
    with browser.new_context() as context:
        a, b = context.new_page(), context.new_page()
        a.goto(url)
        b.goto(url)
        pick(a, 'choice', 'i')
        pick(a, 'act', 'rule')
        pick(a, 'root', 'pum')
        pick(a, 'act', 'roots')
        a.locator('#word').fill('pum')
        case(b, 'shuttle')
        if edit:
            pick(b, 'choice', 'i')
            pick(b, 'act', 'rule')
            pick(b, 'root', 'kim')
            pick(b, 'root', 'gim')
            pick(b, 'act', 'roots')
            pick(b, 'witness', '0')
            case(a, 'weight')
            pick(a, 'choice', 'u')
            pick(a, 'act', 'rule')
            pick(a, 'root', 'sun')

        probe = context.new_page()
        probe.goto(url)
        case(probe, 'key')
        probe.reload()
        draft = probe.locator('#word')
        kept_word = draft.count() == 1 and draft.input_value() == 'pum'
        print('A after refresh:', probe.locator('.task h3').inner_text(),
              'draft:', draft.input_value() if draft.count() else '(no field)')

        if not edit:
            assert kept_word, "Browsing B erased A's unsubmitted prediction"
            return
        case(probe, 'shuttle')
        probe.reload()
        kept_slip = probe.locator('[data-witness="0"]:disabled').count() == 1
        print('B after refresh:', probe.locator('.task h3').inner_text(), 'opened first slip:', kept_slip)
        case(probe, 'weight')
        probe.reload()
        kept_root = probe.locator('[data-root="sun"][aria-pressed="true"]').count() == 1
        print('C after refresh:', probe.locator('.task h3').inner_text(), 'selected first root:', kept_root)
        assert kept_word and kept_slip and kept_root, 'An edit or navigation overwrote another case'


def test_live_badge(browser, url):
    with browser.new_context() as context:
        editor, clerk = context.new_page(), context.new_page()
        editor.goto(url)
        pick(editor, 'choice', 'i')
        pick(editor, 'act', 'rule')
        pick(editor, 'root', 'pum')
        pick(editor, 'act', 'roots')
        draft = editor.locator('#word')
        draft.fill('pu')

        clerk.goto(url)
        case(clerk, 'weight')
        pick(clerk, 'choice', 'u')
        pick(clerk, 'act', 'rule')
        for root in ('sun', 'zun'):
            pick(clerk, 'root', root)
        pick(clerk, 'act', 'roots')
        clerk.locator('#word').fill('sun')
        clerk.locator('#word').press('Enter')
        for card in ('r3', 'r5'):
            pick(clerk, 'evidence', card)
        pick(clerk, 'act', 'certify')
        expect(clerk.locator('.proof-receipt')).to_be_visible()

        badge = editor.locator('[data-file="weight"] em')
        expect(badge).to_be_visible(timeout=3000)
        expect(editor.locator('#progress')).to_have_text('已归档 1 / 3')
        expect(draft).to_have_value('pu')
        expect(draft).to_be_focused()
        pick(clerk, 'act', 'reset')
        expect(badge).to_have_count(0)
        expect(editor.locator('#progress')).to_have_text('已归档 0 / 3')
        expect(draft).to_have_value('pu')
        expect(draft).to_be_focused()


def main(root):
    failures = []
    with ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=root)) as host:
        Thread(target=host.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as pw:
                browser = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
                print('Chromium', browser.version)
                for label, edit in [('stale tab only browses', False), ('interleaved A/B/C edits', True)]:
                    try:
                        print(label)
                        test_pair(browser, f'http://127.0.0.1:{host.server_port}/', edit)
                        print('PASS')
                    except AssertionError as ex:
                        failures.append(str(ex))
                        print('FAIL:', ex)
                try:
                    test_live_badge(browser, f'http://127.0.0.1:{host.server_port}/')
                    print('PASS: other case archived and reopened; live count, badge and focused draft agree')
                except AssertionError as ex:
                    failures.append(str(ex))
                    print('FAIL: live archive status:', ex)
                browser.close()
        finally:
            host.shutdown()
    return bool(failures)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    raise SystemExit(main(parser.parse_args().root.resolve()))
