"""Browser-level replay, score, persistence, responsive and keyboard checks."""
import functools
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright, expect
import tempfile
import os

root=Path(__file__).resolve().parents[1]
out=Path(os.environ.get('EVIDENCE',root/'evidence'))
out.mkdir(parents=True,exist_ok=True)
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=root))
Thread(target=server.serve_forever,daemon=True).start()
url='http://127.0.0.1:'+str(server.server_port)
with sync_playwright() as runtime, tempfile.TemporaryDirectory() as user:
    ctx=runtime.chromium.launch_persistent_context(user,executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),headless=True,args=['--no-sandbox'],viewport={'width':1310,'height':850},device_scale_factor=1)
    page=ctx.pages[0]
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto(url,wait_until='networkidle')
    assert page.title().startswith('Tidal Council')
    assert page.locator('#watch').inner_text()=='WATCH 01 / 08' or '01 / 08' in page.locator('#watch').inner_text()
    page.screenshot(path=out/'desktop.png',full_page=True)
    page.get_by_role('button',name='Inspect Open pool').click()
    assert page.get_by_role('dialog',name='Open pool').is_visible()
    assert 'teal' in page.locator('#dialog-body').inner_text().lower()
    page.keyboard.press('Escape')
    page.locator('#guide').focus();page.keyboard.press('Enter')
    assert page.get_by_role('dialog',name='Field guide').is_visible()
    page.keyboard.press('Escape')
    page.get_by_role('button',name='Retain',exact=True).click()
    assert page.locator('#project').is_visible()
    expected=page.locator('#project').inner_text().split(' / ')[0]
    page.locator('#commit').click()
    expect(page.locator('#score')).to_have_text(expected)
    print('Desktop: receive → score',expected,'→ reopen same autosave.')
    page.close()
    page=ctx.new_page();page.goto(url,wait_until='networkidle');page.on('pageerror',lambda e:errors.append(str(e)))
    expect(page.locator('#watch')).to_contain_text('02 / 08')
    page.locator('#history').click()
    assert page.locator('tbody tr').count()==1
    page.locator('#close').click()
    for watch in range(2,9):
        page.locator('#commit').click(); expect(page.locator('#watch')).not_to_contain_text(f'{watch:02d} / 08')
    assert page.locator('#finished').is_visible()
    page.screenshot(path=out/'terminal.png',full_page=True)
    page.locator('#history').click();assert page.locator('tbody tr').count()==8
    page.locator('#close').click()
    print('Terminal:',page.locator('#instruction').inner_text())
    print('Causal debrief:',page.locator('#forecast').inner_text().replace('\n',' '))
    page.locator('#review-highlight').click()
    assert page.get_by_role('dialog',name='Review watch',exact=False).is_visible()
    assert page.get_by_role('group',name='Compare gate settings').is_visible()
    page.screenshot(path=out/'review.png',full_page=True)
    page.locator('#close').click()
    page.locator('#history').click();page.get_by_role('button',name='Review watch 1',exact=True).click()
    page.locator('[data-review-gate="0"]').click()
    assert '9 more sheltered' in page.locator('.review-effect').inner_text()
    page.locator('#branch').click()
    expect(page.locator('#watch')).to_contain_text('01 / 08')
    expect(page.locator('#score')).to_have_text('0')
    expect(page.get_by_role('button',name='Drain',exact=True)).to_have_attribute('aria-pressed','true')
    for watch in range(1,9):
        page.locator('#commit').click();expect(page.locator('#watch')).not_to_contain_text(f'{watch:02d} / 08')
    print('Historical comparison: Drain added 9 over Retain on watch 1. Branch replay season:',page.locator('#instruction').inner_text())
    page.locator('#history').click();page.get_by_role('button',name='Review watch 6',exact=True).click()
    page.locator('#branch').click()
    expect(page.locator('#watch')).to_contain_text('06 / 08')
    page.reload();expect(page.locator('#watch')).to_contain_text('06 / 08')
    page.locator('#history').click();assert page.locator('tbody tr').count()==5
    page.locator('#close').click()
    for watch in range(6,9):
        page.locator('#commit').click();expect(page.locator('#watch')).not_to_contain_text(f'{watch:02d} / 08')
    print('Branch at watch 6 kept five earlier decisions across reload, then completed normally.')
    page.locator('#replay').click()
    expect(page.locator('#score')).to_have_text('0')
    assert '1847' in page.locator('#seed').inner_text()
    page.locator('#new').click();page.locator('#chosen-seed').fill('42');page.locator('#new-form button').click()
    expect(page.locator('#seed')).to_contain_text('0042')
    print('Desktop: guide via keyboard, history 1 and 8 rows, seed replay and replacement passed.')
    peer=ctx.new_page()
    peer.goto(url,wait_until='networkidle')
    for watch in range(1,5):
        page.locator('#commit').click();expect(page.locator('#watch')).not_to_contain_text(f'{watch:02d} / 08')
    peer.get_by_text('Watch 05 / 08',exact=True).wait_for()
    assert peer.locator('#score').inner_text()==page.locator('#score').inner_text()
    # Simulate a tab whose storage event handler is paused: it retains a stale view.
    stale=ctx.new_page()
    stale.add_init_script("addEventListener('storage', e => e.stopImmediatePropagation(), true)")
    stale.goto(url,wait_until='networkidle')
    page.locator('#commit').click();expect(page.locator('#watch')).to_contain_text('06 / 08')
    assert '05 / 08' in stale.locator('#watch').inner_text()
    stale.locator('#commit').click()
    stale.get_by_text('Watch 06 / 08',exact=True).wait_for()
    assert 'another tab' in stale.locator('#feedback').inner_text()
    assert stale.locator('#score').inner_text()==page.locator('#score').inner_text()
    stale.reload();assert '06 / 08' in stale.locator('#watch').inner_text()
    print('Two live tabs synchronized watch and score. A deliberately stale third tab refreshed before any write.')
    # Queue two commits for the same watch behind the real cross-tab lock.
    page.evaluate('''() => { window.releaseGate = null; navigator.locks.request(
      'tidal-council:season:v1', () => new Promise(resolve => window.releaseGate = resolve)); }''')
    page.wait_for_function('typeof window.releaseGate === "function"')
    peer.get_by_text('Watch 06 / 08',exact=True).wait_for()
    page.locator('#commit').click();peer.locator('#commit').click()
    page.evaluate('releaseGate()')
    page.get_by_text('Watch 07 / 08',exact=True).wait_for()
    peer.get_by_text('Watch 07 / 08',exact=True).wait_for()
    page.reload();assert '07 / 08' in page.locator('#watch').inner_text()
    print('Two pending commits against watch 6 produced one decision, persisted after reload.')
    ctx.close()
    browser=runtime.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),headless=True,args=['--no-sandbox'])
    ctx=browser.new_context(viewport={'width':390,'height':844},device_scale_factor=1,has_touch=True,is_mobile=True,reduced_motion='reduce')
    page=ctx.new_page();page.on('pageerror',lambda e:errors.append(str(e)));page.goto(url,wait_until='networkidle')
    assert page.evaluate('document.documentElement.scrollWidth === innerWidth')
    page.get_by_role('button',name='Inspect Reed edge').tap()
    assert page.get_by_role('dialog',name='Reed edge').is_visible()
    page.locator('#close').tap()
    page.get_by_role('button',name='Drain',exact=True).tap()
    page.screenshot(path=out/'mobile.png',full_page=True)
    page.locator('#commit').tap()
    expect(page.locator('#watch')).to_contain_text('02 / 08')
    page.locator('#history').tap();assert page.locator('tbody tr').count()==1
    page.get_by_role('button',name='Review watch 1',exact=True).tap()
    page.locator('[data-review-gate="2"]').tap()
    assert 'fewer sheltered' in page.locator('.review-effect').inner_text()
    page.set_viewport_size({'width':320,'height':720})
    assert page.locator('dialog').evaluate('e=>e.scrollWidth===e.clientWidth')
    assert not errors,errors
    print('Mobile 390 × 844: touch drain, commit, history, no horizontal overflow. JS errors:',errors)
    print('Browser:',browser.version)
    browser.close()
server.shutdown()
