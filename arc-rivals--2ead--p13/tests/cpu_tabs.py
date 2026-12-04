"""Hold individual Chromium tabs at the boundary of the real 440 ms CPU timer."""
import argparse
import copy
import hashlib
import json
import tempfile
import time
from pathlib import Path

from browser import attach, errors, expect, server, sync_playwright, url
from shared_tabs import book_bytes

HISTORY = [[1, 3], [2, 8], [4, 6], [5, 7]]


def fixture():
    root = dict(opening='sample', mode='cpu', human=1, round=1, previous=None,
                prefix=HISTORY[:2], history=HISTORY)
    child = dict(root, opening='branch', history=HISTORY[:2])
    return dict(format='arc-rivals', version=2, active=0, lines=[
        dict(parent=None, depth=0, state=root), dict(parent=0, depth=2, state=child)])


def load(page, book):
    page.locator('#importBook').set_input_files(dict(
        name='cpu.json', mimeType='application/json', buffer=json.dumps(book).encode()))
    expect(page.locator('#fileStatus')).to_contain_text('已载入')


def open_tab(context):
    p = context.new_page()
    attach(p)
    p.goto(url)
    return p


def saved(page):
    return json.loads(book_bytes(page))


def lengths(book):
    return [len(line['state']['history']) for line in book['lines']]


# Only the CPU timeout is gated. Its native 440 ms timer has to expire before
# release, and the original callback runs on a new browser task. Other timers,
# Web Locks, storage, and UI event delivery continue normally in each tab.
GATE = """() => {
  const later = window.setTimeout.bind(window), cancel = window.clearTimeout.bind(window);
  const waiting = new Map();
  window.cpuGate = {
    log: [],
    ready: () => [...waiting.values()].some(entry => entry.ready),
    release() {
      const pair = [...waiting].find(([, entry]) => entry.ready);
      if (!pair) throw Error('No expired CPU timer');
      const [id, entry] = pair;
      waiting.delete(id);
      later(() => { this.log.push('released'); entry.run(); }, 0);
    }
  };
  window.setTimeout = (fn, delay, ...args) => {
    if (delay !== 440) return later(fn, delay, ...args);
    const start = performance.now();
    const entry = {ready: false, run: () => fn(...args)};
    const id = later(() => {
      entry.ready = true;
      cpuGate.log.push({requested_ms: delay, expired_ms: performance.now() - start});
    }, delay);
    waiting.set(id, entry);
    return id;
  };
  window.clearTimeout = id => { waiting.delete(id); cancel(id); };
}"""


def release(page):
    page.wait_for_function('cpuGate.ready()')
    page.evaluate('cpuGate.release()')


def select(page, index):
    page.locator('#lineSelect').select_option(str(index))
    expect(page.locator('#lineSelect')).to_have_value(str(index))


def reproduce(browser, output):
    context = browser.new_context()
    a = open_tab(context)
    load(a, fixture())
    b = open_tab(context)
    b.evaluate(GATE)
    select(b, 1)
    a.locator('#replayBack').click()
    for _ in range(3):
        a.locator('#next').click()
    expect(a.locator('#count')).to_have_text('3 / 4 针')
    a.locator('#branch').click()
    expect(a.locator('#lineSelect')).to_have_value('2')
    before = saved(a)
    assert lengths(before) == [4, 2, 3]
    b.wait_for_function('cpuGate.ready()')
    held = saved(a)
    assert held == before
    release(b)
    expect(b.locator('#count')).to_have_text('3 / 4 针')
    after = saved(a)
    c = open_tab(context)
    on_open = c.locator('#lineSelect option').all_text_contents()
    c.reload()
    refreshed = c.locator('#lineSelect option').all_text_contents()
    active = c.locator('#lineSelect').input_value()
    if output:
        c.locator('#linesPanel').screenshot(path=output/'C-after-refresh.png')
    with tempfile.TemporaryDirectory() as temp:
        with c.expect_download() as download:
            c.locator('#exportBook').click()
        target = Path(temp)/'book.json'
        download.value.save_as(target)
        exported = json.loads(target.read_text())
        with a.expect_download() as stale_download:
            a.locator('#exportBook').click()
        stale_target = Path(temp)/'original-tab.json'
        stale_download.value.save_as(stale_target)
        stale_export = json.loads(stale_target.read_text())
        clean = browser.new_context()
        fresh = open_tab(clean)
        fresh.locator('#importBook').set_input_files(target)
        expect(fresh.locator('#fileStatus')).to_contain_text('已载入')
        fresh.reload()
        imported = saved(fresh)
        clean.close()
    checks = {
        'only_target_line_changed': len(after['lines']) == 3 and
            after['lines'][0] == before['lines'][0] and after['lines'][2] == before['lines'][2],
        'A_export_includes_B_reply': stale_export['lines'] == after['lines'] and
                                      stale_export['active'] == 2,
        'reply_applied_once': after['lines'][1] == dict(before['lines'][1],
            state=dict(before['lines'][1]['state'], history=HISTORY[:3])),
        'C_three_on_open_and_refresh': len(on_open) == len(refreshed) == 3,
        'latest_selection_preserved': active == '2' and exported['active'] == 2,
        'export_import_refresh_all_three': len(exported['lines']) == 3 and
            exported['lines'] == imported['lines'] == after['lines'],
    }
    timers = b.evaluate('cpuGate.log')
    context.close()
    return {'native_timers': timers, 'B_callback_held': held, 'after_B_callback': after,
            'C_open': on_open, 'C_refreshed': refreshed, 'C_active': active, 'checks': checks}


def two_replies(browser, distinct, human=1, fallback=False):
    context = browser.new_context()
    if fallback:
        # Exercise a browser without Web Locks; IndexedDB remains real.
        context.add_init_script("Object.defineProperty(navigator,'locks',{value:undefined})")
    data = fixture()
    child = data['lines'][1]
    child['state']['human'] = human
    if human == 0:
        child['state']['history'] = HISTORY[:3]
    if distinct:
        other = copy.deepcopy(child)
        other['depth'] = 3
        other['state'].update(prefix=HISTORY[:3], history=HISTORY[:3], human=0)
        data['lines'].append(other)
    a = open_tab(context)
    load(a, data)
    b = open_tab(context)
    for page, index in [(a, 1), (b, 2 if distinct else 1)]:
        page.evaluate(GATE)
        select(page, index)
        page.wait_for_function('cpuGate.ready()')
    if distinct:
        # Both real timers have expired before either callback starts.
        release(b)
        release(a)
        expect(a.locator('#count')).to_have_text('3 / 4 针')
        expect(b.locator('#count')).to_have_text('4 / 4 针')
        final = saved(a)
        checks = {'both_seats_replied': lengths(final) == [4, 3, 4] and
                  final['lines'][1]['state']['history'] == HISTORY[:3] and
                  final['lines'][2]['state']['history'] == HISTORY,
                  'latest_selection_kept': final['active'] == 2}
    else:
        first, second = (a, b) if human else (b, a)
        release(first)
        expected = 3 if human else 4
        expect(first.locator('#count')).to_have_text(f'{expected} / 4 针')
        first_write = book_bytes(first)
        release(second)
        expect(second.locator('#count')).to_have_text(f'{expected} / 4 针')
        final = saved(second)
        checks = {'one_reply_only': final['lines'][1]['state']['history'] == HISTORY[:expected],
                  'duplicate_makes_no_write': book_bytes(second) == first_write}
    checks['original_intact'] = final['lines'][0] == data['lines'][0]
    timers = [page.evaluate('cpuGate.log') for page in (a, b)]
    context.close()
    return {'lengths': lengths(final), 'timers': timers, 'checks': checks}


def replaced_while_waiting(browser):
    context = browser.new_context()
    a = open_tab(context)
    data = fixture()
    load(a, data)
    b = open_tab(context)
    b.evaluate(GATE)
    select(b, 1)
    b.wait_for_function('cpuGate.ready()')
    # Even an identical imported line at the same index belongs to a new book.
    load(a, data)
    before = book_bytes(a)
    release(b)
    b.wait_for_function("cpuGate.log.includes('released')")
    expect(b.locator('#count')).not_to_have_text('2 / 4 针')
    unchanged = book_bytes(a) == before
    context.close()
    return {'checks': {'replacement_untouched': unchanged}}


def fork_after_reply(browser):
    context = browser.new_context()
    a = open_tab(context)
    load(a, fixture())
    b = open_tab(context)
    b.evaluate(GATE)
    select(b, 1)
    release(b)
    expect(b.locator('#count')).to_have_text('3 / 4 针')
    reply = saved(b)['lines'][1]
    a.locator('#timeline button').nth(2).click()
    a.locator('#branch').click()
    expect(a.locator('#lineSelect')).to_have_value('2')
    final = saved(a)
    context.close()
    return {'lengths': lengths(final), 'checks': {
        'later_foreground_fork_keeps_reply': lengths(final) == [4, 3, 3] and
                                             final['lines'][1] == reply}}


def untouched_timer(browser):
    context = browser.new_context()
    a = open_tab(context)
    load(a, fixture())
    b = open_tab(context)
    start = time.monotonic()
    select(b, 1)
    expect(b.locator('#prompt')).to_have_text('电脑正在选孔')
    # Dispatch the five real A controls within B's native timer window.
    # This run installs no timer gate and uses unmodified browser clocks.
    a.evaluate("""() => {
      for (const id of ['replayBack','next','next','next','branch'])
        document.getElementById(id).click();
    }""")
    expect(a.locator('#lineSelect')).to_have_value('2')
    before = lengths(saved(a))
    fork_ms = round((time.monotonic()-start)*1000)
    assert before == [4, 2, 3], 'The pre-reply interleaving was not exercised'
    expect(b.locator('#count')).to_have_text('3 / 4 针')
    after = lengths(saved(a))
    reply_ms = round((time.monotonic()-start)*1000)
    c = open_tab(context)
    c.reload()
    count = c.locator('#lineSelect option').count()
    context.close()
    return {'before': before, 'after': after, 'A_fork_observed_ms': fork_ms,
            'B_reply_observed_ms': reply_ms, 'C_menu_count': count,
            'checks': {'unmodified_timer_preserves_third_line': after == [4, 3, 3] and count == 3}}


def immediate_reload(browser):
    context = browser.new_context()
    a = open_tab(context)
    data = fixture()
    for line in data['lines']:
        line['state']['mode'] = 'local'
    load(a, data)
    select(a, 1)
    blocker = open_tab(context)

    def hold_writer():
        blocker.evaluate("""() => new Promise(ready => {
          navigator.locks.request('arc-rivals-game.v1', () => new Promise(release => {
            window.releaseWriter = release; ready();
          }));
        })""")

    hold_writer()
    for hole in (4, 6):
        a.locator(f'#hole{hole}').click()
    a.locator('#commit').click()
    a.reload()
    blocker.evaluate('releaseWriter()')
    expect(a.locator('#count')).to_have_text('3 / 4 针')
    move = saved(a)
    hold_writer()
    a.locator('#timeline button').nth(1).click()
    a.locator('#branch').click()
    a.reload()
    blocker.evaluate('releaseWriter()')
    expect(a.locator('#lineSelect option')).to_have_count(3)
    final = saved(a)
    context.close()
    return {'checks': {
        'confirmed_move_survives_reload': move['lines'][1]['state']['history'] == HISTORY[:3],
        'confirmed_fork_survives_reload_once': lengths(final) == [4, 3, 2] and
                                              final['lines'][2]['parent'] == 1}}


def run(output):
    if output:
        output.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path='/usr/bin/chromium')
        script = pw.request.new_context().get(url+'app.js').body()
        blob = hashlib.sha1(b'blob '+str(len(script)).encode()+b'\0'+script).hexdigest()
        report = {'browser': browser.version, 'app_blob': blob, 'origin': url,
                  'ticket': reproduce(browser, output)}
        report['duplicate_first_seat'] = two_replies(browser, False, human=1)
        report['duplicate_second_seat'] = two_replies(browser, False, human=0)
        report['distinct_simultaneous'] = two_replies(browser, True)
        report['distinct_indexeddb'] = two_replies(browser, True, fallback=True)
        report['replaced_book'] = replaced_while_waiting(browser)
        report['reply_before_fork'] = fork_after_reply(browser)
        report['untouched_timer'] = untouched_timer(browser)
        report['immediate_reload'] = immediate_reload(browser)
        report['errors'] = list(errors)
        browser.close()
    if output:
        (output/'trace.json').write_text(json.dumps(report, indent=2, ensure_ascii=False)+'\n')
    print('ticket:', lengths(report['ticket']['B_callback_held']), '->',
          lengths(report['ticket']['after_B_callback']), report['ticket']['checks'])
    checks = {f'{case}.{key}': value for case, result in report.items()
              if isinstance(result, dict) for key, value in result.get('checks', {}).items()}
    failed = [key for key, passed in checks.items() if not passed]
    print(f'{len(checks) - len(failed)}/{len(checks)} passed; failures: {failed}; page errors: {errors}')
    assert not failed and not errors


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path)
    try:
        run(parser.parse_args().output)
    finally:
        server.shutdown()
