"""Check same-prefix value, selected alternatives, playable variation and real touch."""
import json
from pathlib import Path
from browser import sync_playwright, expect, server, setup, play, attach, errors, url
from variations import scenario

out=Path(__file__).resolve().parents[1]/'evidence'/'v3'
out.mkdir(exist_ok=True)
report=[]
def check_comparison(page):
    expect(page.locator('#sharedPrefix')).to_contain_text('A 1–3。轮到套线手')
    expect(page.locator('#candidate0')).to_have_value('2–8')
    expect(page.locator('#candidate1')).to_have_value('4–5')
    expect(page.locator('#plan0')).to_contain_text('过线 +1 · 套线 +0')
    expect(page.locator('#plan1')).to_contain_text('过线 +0 · 套线 +0')
    expect(page.locator('#plan0 .planScore b')).to_have_text('0')
    expect(page.locator('#plan1 .planScore b')).to_have_text('-1')
    expect(page.locator('#plan0')).to_contain_text('C 4–6 → D 5–7')
    expect(page.locator('#plan1')).to_contain_text('C 2–7 → D 6–8')
    expect(page.locator('#verdict')).to_contain_text('2–8，套线手能比另一针多保住 1 分')
def shot(page,target):
    page.evaluate('document.fonts.ready')
    page.screenshot(path=out/target,animations='disabled')
try:
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--disable-dev-shm-usage'])
        desktop=b.new_page(viewport={'width':1280,'height':800})
        attach(desktop);desktop.goto(url)
        shot(desktop,'desktop-play.png')
        scenario(desktop)
        desktop.locator('#compareOpen').click();check_comparison(desktop)
        expect(desktop.locator('#plan0')).to_contain_text('原谱 · 实战 2 ∶ 2')
        expect(desktop.locator('#plan1')).to_contain_text('变体 1 · 实战 2 ∶ 1')
        shot(desktop,'desktop-comparison.png')
        desktop.locator('#candidate1').select_option('2–8')
        expect(desktop.locator('#verdict')).to_contain_text('同一针')
        desktop.locator('#candidate1').select_option('4–5')
        desktop.locator('#try0').click()
        expect(desktop.locator('#lineSelect option:checked')).to_contain_text('变体 2 · 2 针 · 1 ∶ 0')
        expect(desktop.locator('#turn')).to_contain_text('过线手行针')
        desktop.locator('#sourceLine').click()
        expect(desktop.locator('#lineSelect option:checked')).to_contain_text('变体 1 · 4 针 · 2 ∶ 1')
        report.append('Compared both completed branches at A 1–3. Checked immediate points, minimax role margin, principal line, actual terminal and selectable variation.')
        desktop.locator('#lineSelect').select_option('0')
        desktop.locator('#timeline button').nth(2).click();desktop.locator('#branch').click()
        desktop.locator('#compareOpen').click()
        expect(desktop.locator('#verdict')).to_contain_text('余下只有这一针')
        report.append('At a fork with two free holes, the only legal continuation is labeled forced.')
        mobile=b.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,reduced_motion='reduce')
        attach(mobile);mobile.goto(url)
        for hole in [4,6]:mobile.locator(f'#hole{hole}').tap()
        shot(mobile,'mobile-play.png')
        setup(mobile,'gift');mobile.locator('#compareOpen').tap();check_comparison(mobile)
        shot(mobile,'mobile-comparison.png')
        dlg=mobile.locator('#compare').bounding_box()
        assert dlg['x']>=0 and dlg['x']+dlg['width']<=390
        assert mobile.locator('#compare').evaluate('(d)=>d.scrollWidth===d.clientWidth')
        mobile.locator('#try1').tap()
        for pair in [[2,7],[6,8]]:play(mobile,pair,True)
        expect(mobile.locator('#turn')).to_contain_text('过线手胜 1 分')
        mobile.reload();mobile.locator('#sourceLine').tap()
        expect(mobile.locator('#lineSelect option:checked')).to_contain_text('原谱 · 1 针 · 0 ∶ 0')
        expect(mobile.locator('#turn')).to_contain_text('乙 · 套线手')
        report.append('390×844 comparison stayed within dialog; touch trial from 4–5 finished 2–1; reload and restore returned to one-stitch source, nesting to act.')
        b.close()
    assert not errors, errors
    print(json.dumps({'checks':report,'pageErrors':errors},indent=2))
finally:server.shutdown()
