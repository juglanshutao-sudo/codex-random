import json, re, sys
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
work=Path(__file__).resolve().parent
site=work/'site'
url=sys.argv[1] if len(sys.argv)>1 else 'http://127.0.0.1:12816/'
fresh=lambda page: page.goto(url)
def read(page,selector):return page.locator(selector).inner_text()
def draft(page):return page.locator('#sockets button').evaluate_all("(els) => els.map(e => e.querySelector('.bead')?.textContent || '_').join('')")
def current(page):return (read(page,'#seed'),read(page,'#rounds'),draft(page),page.locator('#sockets .active').get_attribute('aria-label'))
def submit(page,guess):page.keyboard.type(guess); expect(page.locator('#submit')).to_be_focused(); page.keyboard.press('Enter')
def upload(page,data):
    with page.expect_file_chooser() as fc: page.locator('#import').click()
    fc.value.set_files(data)
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    print('Chromium',b.version)
    p=b.new_page(viewport={'width':1320,'height':850},accept_downloads=True);fresh(p)
    errors=[];p.on('pageerror',lambda e: errors.append(str(e)))
    assert '重复' in read(p,'.intro')
    p.locator('#rules').click();expect(p.locator('#modal')).to_contain_text('同位 2');p.keyboard.press('Escape')
    p.locator('#hint').click();expect(p.locator('#hint-box')).to_contain_text('最多剩');expect(p.locator('#rounds')).to_contain_text('0 / 8');p.locator('#adopt').click()
    assert draft(p)=='1122';expect(p.locator('#rounds')).to_contain_text('0 / 8');p.locator('#submit').click();expect(p.locator('#remaining')).to_have_text('256')
    p.keyboard.type('25');p.locator('[data-slot="0"]').focus();p.keyboard.press('Enter');p.keyboard.type('4');assert draft(p)=='45__'
    p.keyboard.press('Backspace');assert draft(p)=='4___'
    saved=current(p);p.reload();assert current(p)==saved;print('partial edit + restore',saved)
    p.locator('[data-color="6"]').focus();p.keyboard.press('Enter');assert draft(p)=='46__';p.keyboard.type('23')
    p.locator('[data-slot="0"]').focus();p.keyboard.press('Enter');p.locator('[data-color="1"]').focus();p.keyboard.press('Enter')
    assert draft(p)=='1623';expect(p.locator('#rounds')).to_contain_text('1 / 8')
    p.locator('#new').click();p.locator('#new-seed').fill('4294967296');p.locator('#start').click();expect(p.locator('#dialog-error')).to_contain_text('4294967295')
    p.locator('#new-seed').fill('42');p.locator('#start').click();submit(p,'1122');p.keyboard.type('56')
    saved=current(p);stored=p.evaluate("localStorage.getItem('wick-theatre/1')")
    upload(p,site/'fixtures/opening-night.json');expect(p.locator('.analysis-box strong')).to_have_text('开场')
    p.locator('#next').click();p.locator('#try-branch summary').click();p.locator('#branch-code').fill('1799');p.locator('#branch-code').press('Enter');expect(p.locator('#branch-result')).to_contain_text('四位')
    p.locator('#branch-code').fill('1344');p.locator('#branch-code').press('Enter');rows=p.locator('.branches tbody tr')
    print('forecast sum, 0/1',sum(int(row.locator('td').last.inner_text()) for row in rows.all()),rows.filter(has_text='0 / 1').locator('td').last.inner_text())
    assert sum(int(row.locator('td').last.inner_text()) for row in rows.all())==256
    assert rows.filter(has_text='0 / 1').locator('td').last.inner_text()=='44'
    p.locator('#next').click();p.locator('#prev').click()
    print('after step2, return step1: details open, value',p.locator('#try-branch').evaluate('d=>d.open'),repr(p.locator('#branch-code').input_value()))
    p.keyboard.press('Escape');assert current(p)==saved;assert p.evaluate("localStorage.getItem('wick-theatre/1')")==stored
    with p.expect_download() as dl:p.locator('#export').click()
    file=work/'results'/'live-replay.json';dl.value.save_as(file)
    assert json.loads(file.read_text())['seed']==42 and len(json.loads(file.read_text())['turns'])==1
    broken=json.loads((site/'fixtures/opening-night.json').read_text());broken['turns'][0]['remaining']+=1
    upload(p,{'name':'bad.json','mimeType':'application/json','buffer':json.dumps(broken).encode()});expect(p.locator('#notice')).to_contain_text('第 1 幕');assert current(p)==saved;p.reload();assert current(p)==saved
    print('own state unchanged through import, preview, own export, interrupted import, reload',saved)
    upload(p,site/'fixtures/opening-night.json')
    for i in range(4):p.locator('#next').click()
    expect(p.locator('#next')).to_be_disabled();expect(p.locator('#try-branch')).to_have_count(0);p.keyboard.press('Escape')
    m=b.new_page(viewport={'width':390,'height':844},device_scale_factor=1,is_mobile=True,has_touch=True);fresh(m)
    for guess in ['1122','1344']:
        for c in guess:m.locator(f'[data-color="{c}"]').tap()
        m.locator('#submit').tap()
    note=m.locator('#last-note').bounding_box();button=m.locator('#submit').bounding_box()
    assert note['y']>=0 and note['y']+note['height']<=844 and button['y']+button['height']<=844
    expect(m.locator('#last-note')).to_contain_text('3 同位，0 异位');expect(m.locator('#remaining')).to_have_text('9')
    assert m.evaluate('document.documentElement.scrollWidth===innerWidth')
    m.screenshot(path=work/'results'/'mobile-after-two.png')
    print('mobile, note/submit Y and heights',note['y'],note['height'],button['y'],button['height'])
    assert not errors,errors
    print('PASS interaction, storage, validation and index-based replay; no desktop pageerrors')
    b.close()
