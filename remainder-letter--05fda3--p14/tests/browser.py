"""Exercise the offline document through its visible controls."""
import argparse
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import tempfile
from pathlib import Path
from xml.etree import ElementTree as ET
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('--screens', type=Path)
args = parser.parse_args()
if args.screens:
    args.screens.mkdir(parents=True, exist_ok=True)

def snapshot(page, label):
    if args.screens:
        page.screenshot(path=args.screens / (label + '.png'), animations='disabled')

def run_play(page):
    for _ in range(40):
        page.locator('#hint').click()
        action = page.locator('.hinted')
        if not action.count():
            break
        action.click()
    else:
        raise AssertionError('hint did not converge')
    page.locator('#check').click()
    assert page.locator('#proof').is_visible()

def source(page):
    return ''.join(page.locator('.glyph').all_text_contents())

def overlay(page, keep=None):
    with page.expect_download() as event:
        page.locator('#save').click()
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / 'proof.svg'
        event.value.save_as(f)
        if keep and args.screens:
            (args.screens/keep).write_bytes(f.read_bytes())
        xml = ET.parse(f).getroot()
        indexes = [(int(x.attrib['data-index']), x.text) for x in xml.iter() if 'data-index' in x.attrib]
        assert len(set(i for i, _ in indexes)) == len(indexes)
        assert ''.join(v for _,v in sorted(indexes)) == source(page)
        address_lists, poems = [], []
        for side, group in enumerate(('red','green')):
            layer = next(x for x in xml.iter() if x.attrib.get('id') == 'layer-'+group)
            address_lists.append([int(x.attrib['data-index']) for x in layer if 'data-index' in x.attrib])
            text = ''.join(x.text for x in layer if 'data-index' in x.attrib)
            assert text == ''.join(page.locator('.poem').nth(side).locator('p').all_text_contents())
            poems.append([x.text for x in layer if x.tag.endswith('text') and 'data-index' not in x.attrib][1:])
        print('SVG address reconstruction =',len(indexes),'positions in two layers, edition',xml.attrib['data-edition'],'of',xml.attrib['data-edition-count'])
        return int(xml.attrib['data-edition']),address_lists,poems

def compare_editions(page, small):
    mine=int(page.locator('#ordinal').input_value())
    alt=3-mine
    original=overlay(page, 'night-proof.svg' if not small else None)
    physical=page.locator('.glyph').evaluate_all("els=>els.map(e=>e.getAttribute('aria-pressed'))")
    page.locator('#ordinal').fill('3')
    page.locator('#editionForm button[type=submit]').click()
    assert '仍在查看第' in page.locator('#editionStatus').inner_text()
    page.locator('#ordinal').fill(str(alt))
    page.locator('#editionForm button[type=submit]').click()
    assert page.locator('#mine').is_enabled() and '相异' in page.locator('#editionStatus').inner_text()
    nights=[i+1 for i,x in enumerate(source(page)) if x=='夜']
    page.locator('#play').fill(str(nights[0]))
    alternative=overlay(page,'night-alternate.svg' if not small else None)
    assert mine==original[0] and alt==alternative[0] and original[2]==alternative[2]
    assert set(original[1][0]) ^ set(alternative[1][0]) == set(nights)
    assert page.locator('.glyph').evaluate_all("els=>els.map(e=>e.getAttribute('aria-pressed'))") == physical
    assert str(nights[0]) in page.locator('#readingPosition').inner_text()
    page.locator('#editionHead').scroll_into_view_if_needed()
    snapshot(page,'mobile-editions' if small else 'desktop-editions')
    page.locator('#mine').click()
    assert page.locator('#ordinal').input_value()==str(mine) and page.locator('#mine').is_disabled()
    assert overlay(page)==original
    print('相同双诗，配字号',mine,'→',alt,'→',mine,'; 两个原稿地址 =',nights,'; 原选法及两份 SVG 已核对')

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args): pass

server = ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(ROOT)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    errors=[]
    for width,height,small in [(1280,900,False),(390,844,True)]:
        ctx=browser.new_context(viewport={'width':width,'height':height},has_touch=small,
                                reduced_motion='reduce',accept_downloads=True)
        page=ctx.new_page()
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.on('request',lambda r:errors.append(r.url) if r.url.startswith(('http:','https:')) and not r.url.startswith(url) else None)
        page.goto(url + 'index.html',wait_until='load')
        page.locator('#help').click(); assert page.locator('dialog').is_visible()
        page.keyboard.press('Escape')
        page.locator('#check').click(); assert '还差' in page.locator('#status').inner_text()
        # Change a glyph by keyboard, back out, and then make progress manually.
        chips=page.locator('.glyph')
        chips.nth(0).focus();page.keyboard.press('ArrowRight')
        assert chips.nth(1).evaluate('el=>document.activeElement===el')
        page.keyboard.press('Space');assert chips.nth(1).get_attribute('aria-pressed')=='false'
        page.locator('#undo').click();assert chips.nth(1).get_attribute('aria-pressed')=='true'
        for i in [2,3,4,5,6,7,8]:
            if small: chips.nth(i).tap()
            else: chips.nth(i).click()
        page.locator('#hint').click()
        assert page.locator('.hinted').count()==1
        assert page.locator('.hinted').get_attribute('data-badge') == '22→朱'
        assert '22' in page.locator('.cardA .arrival').inner_text()
        page.locator('#title').click()
        page.evaluate('scrollTo(0,0)')
        snapshot(page,'mobile-play' if small else 'desktop-play')
        assert page.evaluate('document.documentElement.scrollWidth === innerWidth')
        print(f'{width}x{height} original box = {page.locator("#original").bounding_box()}')
        if not small:
            for book in range(3):
                page.locator('#letter').select_option(str(book))
                for way in range(2):
                    page.locator('#route').select_option(str(way))
                    run_play(page)
                    assert len(source(page)) == sum(len(''.join(s.locator('p').all_text_contents()))
                                                     for s in page.locator('.poem').all())
                    page.locator('#play').fill('0');page.locator('#next').click()
                    assert page.locator('#counter').inner_text().startswith('1 / ')
                    page.locator('#prev').click()
                    assert page.locator('#trace .future').count()==len(source(page))
                    if book==1 and way==0:
                        nights=[i for i,x in enumerate(source(page)) if x=='夜']
                        assert len(nights)==2
                        for k in nights: chips.nth(k).click()
                        page.locator('#check').click();assert page.locator('#proof').is_visible()
                        compare_editions(page,False)
                    print('solved',page.locator('#title').inner_text(),way+1)
            page.locator('#again').click();assert not page.locator('#proof').is_visible()
            page.locator('#undo').click();assert page.locator('#proof').is_visible()
            page.locator('#other').click();assert page.locator('#route').input_value()=='0'
            page.locator('#route').select_option('2')
            page.locator('.freechar').first.click()
            assert page.locator('.cardA .poem p').count()==2
            page.locator('#check').click();overlay(page)
            page.reload()
            page.locator('#letter').select_option('2');page.locator('#route').select_option('2')
            assert page.locator('#proof').is_visible() and page.locator('.cardA .poem p').count()==2
            for i in [0,1]: chips.nth(i).click()
            page.locator('#check').click();assert '空的' in page.locator('#status').inner_text()
            print('free lines, empty-side rejection, reload, reset, undo, alternate reading verified')
        else:
            run_play(page)
            page.locator('#play').fill('14')
            assert '第 14 位「寄」 → 青笺第 5 字' == page.locator('#readingPosition').inner_text()
            assert page.locator('#trace .current').inner_text() == '寄' and page.locator('.cardB .current').inner_text()=='寄'
            print('visible V2 landmarks: 22→朱,',page.locator('#readingPosition').inner_text(),'; unread color =',page.locator('.trace .future').first.evaluate('e=>getComputedStyle(e).color'))
            snapshot(page,'mobile-proof')
            overlay(page)
            page.locator('#other').tap()
            assert page.locator('#route').input_value()=='1'
            page.locator('#letter').select_option('1')
            run_play(page);compare_editions(page,True)
            page.locator('#route').select_option('2')
            raw=source(page)
            night=raw.index('夜')
            chips.nth(night).tap();chips.nth(raw.index('我')).tap()
            page.locator('.freechar[data-index="'+str(night)+'"]').tap()
            page.locator('#check').tap()
            own=int(page.locator('#ordinal').input_value())
            before=overlay(page)
            assert before[2][0] == ['把灯夜','我']
            page.locator('#ordinal').fill(str(3-own));page.locator('#editionForm button[type=submit]').tap()
            after=overlay(page)
            assert before[2] == after[2] and before[1] != after[1]
            print('自由断行在换稿后保留：','／'.join(after[2][0]))
            assert page.evaluate('document.documentElement.scrollWidth === innerWidth')
        ctx.close()
    assert not errors,errors
    print('JS errors = 0; external HTTP(S) requests = 0')
    browser.close()
server.shutdown()
