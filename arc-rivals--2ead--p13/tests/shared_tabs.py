"""Replay the stale-tab navigation regression through actual Chromium controls."""
import argparse
import hashlib
import json
import tempfile
from pathlib import Path

from browser import attach, errors, expect, play, server, sync_playwright, url


def book_bytes(page):
    return page.evaluate("localStorage.getItem('arc-rivals-game.v1')")


def snapshot(page):
    return {
        'menu': page.locator('#lineSelect option').all_text_contents(),
        'selected': page.locator('#lineSelect').input_value(),
        'saved_lines': json.loads(book_bytes(page))['lines'],
    }


def fork_at_two(page):
    page.locator('#replayBack').click()
    for _ in range(2):
        page.locator('#next').click()
    expect(page.locator('#count')).to_have_text('2 / 4 针')
    page.locator('#branch').click()


def run(output):
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path='/usr/bin/chromium')
        context = browser.new_context(viewport={'width': 1280, 'height': 800})

        def open_tab():
            page = context.new_page()
            attach(page)
            page.goto(url)
            return page

        a = open_tab()
        script = context.request.get(url + 'app.js').body()
        blob = hashlib.sha1(b'blob ' + str(len(script)).encode() + b'\0' + script).hexdigest()
        play(a, (4, 6))
        play(a, (5, 7))
        fork_at_two(a)
        b = open_tab()
        expect(b.locator('#lineSelect option')).to_have_count(2)
        two = snapshot(b)
        fork_at_two(a)
        expect(a.locator('#lineSelect option')).to_have_count(3)
        three = snapshot(a)
        assert [line['parent'] for line in three['saved_lines']] == [None, 0, 1]

        before_switch = book_bytes(a)
        if output:
            output.mkdir(parents=True, exist_ok=True)
            a.locator('#linesPanel').screenshot(path=output / 'A-third-line.png')
            b.locator('#linesPanel').screenshot(path=output / 'B-before-return.png')

        # B's only action between opening it and measuring the result is navigation.
        b.locator('#sourceLine').click()
        after_switch = snapshot(b)
        bytes_unchanged = book_bytes(b) == before_switch
        c = open_tab()
        on_open = snapshot(c)
        c.reload()
        after_reload = snapshot(c)
        b.reload()
        b_reloaded = snapshot(b)
        # Download the selected book and import it into a separate, empty profile.
        with tempfile.TemporaryDirectory() as directory:
            with b.expect_download() as download:
                b.locator('#exportBook').click()
            target = Path(directory) / 'export.json'
            download.value.save_as(target)
            exported = json.loads(target.read_text())
            imported = browser.new_page()
            attach(imported)
            imported.goto(url)
            imported.locator('#importBook').set_input_files(target)
            expect(imported.locator('#fileStatus')).to_contain_text('已载入')
            imported.reload()
            roundtrip = snapshot(imported)
            imported.locator('#lineSelect').select_option('1')
            imported.locator('#sourceLine').click()
            sample = Path(__file__).resolve().parents[1] / 'examples' / 'sacrifice.json'
            imported.locator('#importBook').set_input_files(sample)
            expect(imported.locator('#lineSelect')).to_have_value('1')
            imported.reload()
            replacement = snapshot(imported)
        checks = {
            'navigation_leaves_content_bytes_unchanged': bytes_unchanged,
            'return_refreshes_B_menu': len(after_switch['menu']) == 3,
            'C_opens_on_selected_source': on_open['selected'] == '0',
            'export_preserves_selection_and_all_lines': exported['active'] == 0 and
                                                       exported['lines'] == three['saved_lines'],
            'import_and_reload_match_export': roundtrip['selected'] == '0' and
                                              roundtrip['saved_lines'] == exported['lines'],
            'replacement_uses_imported_selection': replacement['selected'] == '1' and
                                                   replacement['saved_lines'] == json.loads(sample.read_text())['lines'],
            'switch_preserves_every_line': after_switch['saved_lines'] == three['saved_lines'],
            'new_tab_has_three': len(on_open['menu']) == 3,
            'refresh_keeps_all_three': len(after_reload['menu']) == 3 and
                                       after_reload['saved_lines'] == three['saved_lines'],
            'selection_survives_reload': b_reloaded['selected'] == '0',
            'no_page_errors': not errors,
        }
        report = {
            'browser': browser.version, 'app_js_git_blob': blob, 'same_origin': url,
            'actions': ['A completes sample', 'A: replay, next, next, fork',
                        'B opens', 'A: replay, next, next, fork', 'B: return to source',
                        'C opens', 'C reloads', 'B reloads'],
            'B_on_open': two, 'A_after_second_fork': three, 'B_after_switch': after_switch,
            'C_on_open': on_open, 'C_after_reload': after_reload, 'B_after_reload': b_reloaded,
            'import_after_reload': roundtrip, 'checks': checks, 'page_errors': list(errors),
        }
        if output:
            (output / 'trace.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
            c.locator('#linesPanel').screenshot(path=output / 'C-refreshed.png')
            # Show which last variation can actually be reached from the refreshed menu.
            c.locator('#lineSelect').select_option(index=len(after_reload['menu']) - 1)
            c.locator('#linesPanel').screenshot(path=output / 'C-last-available.png')
        print(json.dumps({'blob': blob, 'counts': [len(s['menu']) for s in
                         [two, three, after_switch, on_open, after_reload, b_reloaded]],
                         'checks': checks}, ensure_ascii=False))
        assert all(checks.values()), checks


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path)
    try:
        run(parser.parse_args().output)
    finally:
        server.shutdown()
