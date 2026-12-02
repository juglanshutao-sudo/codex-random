"""Exercise the offline edition using a local Chromium. Write artifacts only with --capture."""
import argparse
import json
import functools
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import shutil
import tempfile

from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('--capture', type=Path, help='Destination for screenshots and the A4 reading')
args = parser.parse_args()
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

server = ThreadingHTTPServer(('127.0.0.1',0), functools.partial(Quiet,directory=root))
threading.Thread(target=server.serve_forever, daemon=True).start()
url = 'http://127.0.0.1:%d/index.html' % server.server_port
with server, tempfile.TemporaryDirectory(prefix='verse-wheel-p10-') as tmp, sync_playwright() as p:
    out = args.capture or Path(tmp)
    out.mkdir(parents=True, exist_ok=True)
    b = p.chromium.launch(executable_path=shutil.which('chromium'), args=['--disable-dev-shm-usage'])
    page = b.new_page(viewport={'width': 1360, 'height': 900}, reduced_motion='reduce')
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.goto(url)
    page.locator('#hinge').wait_for(state='attached')
    page.evaluate('document.fonts.ready')
    source = page.locator('#pages .beat p').all_text_contents()
    assert len(source) == 6 and source[-1] == ''
    assert not page.locator('#beat6').is_visible() and not page.locator('#hinge :checked').count()
    assert page.locator('#save').is_disabled() and page.locator('#print').is_disabled()
    page.screenshot(path=out/'desktop.png')
    page.get_by_role('link', name='到第五章决定去向').click()
    page.screenshot(path=out/'awaiting-choice.png')
    page.get_by_role('radio', name='留在此岸').check()
    keep = page.locator('#pages .beat p').all_text_contents()
    assert keep[:5] == source[:5] and keep[5]
    assert page.locator('#beat6').is_visible()
    assert 'act=keep' in page.url
    page.screenshot(path=out/'decision.png')
    page.reload()
    assert page.locator('#pages .beat p').all_text_contents() == keep
    page.locator('#parallel-open summary').click()
    page.locator("#parallel-page .twin section p").first.wait_for()
    twins=page.locator('#parallel-page .twin section p').all_text_contents()
    common=page.locator('#parallel-page .common').all_text_contents()
    assert len(twins)==len(common)==2 and all(twins) and twins[0]!=twins[1]
    assert common[0]+twins[0]+common[1]==keep[5]
    page.locator('#parallel-open').scroll_into_view_if_needed()
    page.screenshot(path=out/'paired-endings.png')
    with page.expect_download() as event: page.locator('#save-pair').click()
    pair_path=out/'paired-edition.html'
    event.value.save_as(pair_path)
    hardcopy=b.new_page()
    hardcopy.set_content(pair_path.read_text())
    assert hardcopy.locator('main > h2').count()==6 and hardcopy.locator('script, [src], [href]').count()==0
    assert hardcopy.locator('footer p').count()==2
    assert hardcopy.locator('.twin p').all_text_contents()==twins
    hardcopy.close()
    page.get_by_role('radio',name='带去对岸').check()
    assert common[0]+twins[1]+common[1]==page.locator('#beat6 p').inner_text()
    assert page.locator('#pages .beat p').all_text_contents()[:5]==keep[:5]
    page.get_by_label('种子', exact=True).fill('北 岸+&')
    page.get_by_label('交接物', exact=True).select_option('bell')
    page.get_by_role('button',name='用这枚种子排印').click()
    assert page.locator('#title').inner_text() == '响的那一半' and 'motif=bell' in page.url
    pending_url=page.url
    assert 'act=choose' in pending_url and not page.locator('#beat6').is_visible()
    page.reload()
    assert page.url==pending_url and not page.locator('#hinge :checked').count()
    page.get_by_role('radio',name='带去对岸').check()
    with page.expect_download() as event: page.get_by_role('button',name='下载本卷文本').click()
    txt=Path(event.value.path()).read_text()
    assert page.locator('#beat6 p').inner_text() in txt
    assert 'v=1&seed=' in txt
    page.get_by_role('button',name='换种子').click()
    assert '江记-' in page.locator('#seed').input_value()
    page.goto(url+'#invalid')
    assert '书签' in page.locator('#status').inner_text()
    page.goto(url)
    page.set_viewport_size({'width':390,'height':844})
    page.evaluate('window.scrollTo(0,0)')
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    page.screenshot(path=out/'mobile.png')
    page.get_by_role('radio',name='带去对岸').check()
    page.locator('#parallel-open summary').click()
    page.locator('#parallel-page .twin p').first.wait_for()
    page.locator('#parallel-open').scroll_into_view_if_needed()
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    page.screenshot(path=out/'mobile-comparison.png')
    page.set_viewport_size({'width':1360,'height':900})
    page.goto(url+'#v=1&seed=芦花白&motif=button&act=cross')
    assert page.locator('#beat6').is_visible() and '旧蓝线照样露着' in page.locator('#beat6 p').inner_text()
    page.emulate_media(media='print')
    assert not page.locator('#compose').is_visible() and not page.locator('#hinge').is_visible()
    page.pdf(path=out/'folio.pdf',prefer_css_page_size=True,display_header_footer=False)
    assert not errors, errors
    print(json.dumps({'chromium':b.version,'desktop':[1360,900],'mobile':[390,844],
          'serving':'loopback :0','tests':['new reader withheld ending','pending bookmark','V1 explicit bookmark','paired ending reconstruction','detached HTML export','regenerate','restore bookmark','different ending','download','random seed','bad bookmark','print','narrow viewport'],
          'page_errors':errors},ensure_ascii=False))
    b.close()
