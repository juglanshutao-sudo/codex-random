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
    page.locator('#beat6').wait_for()
    page.evaluate('document.fonts.ready')
    source = page.locator('#pages .beat p').all_text_contents()
    assert len(source) == 6
    page.screenshot(path=out/'desktop.png')
    page.get_by_role('link', name='到第五章决定去向').click()
    page.get_by_role('radio', name='留在此岸').check()
    keep = page.locator('#pages .beat p').all_text_contents()
    assert keep[:5] == source[:5] and keep[5] != source[5]
    assert 'act=keep' in page.url
    page.screenshot(path=out/'decision.png')
    page.reload()
    assert page.locator('#pages .beat p').all_text_contents() == keep
    page.get_by_label('种子', exact=True).fill('北 岸+&')
    page.get_by_label('交接物', exact=True).select_option('bell')
    page.get_by_role('button',name='用这枚种子排印').click()
    assert page.locator('#title').inner_text() == '响的那一半' and 'motif=bell' in page.url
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
    page.set_viewport_size({'width':1360,'height':900})
    page.emulate_media(media='print')
    assert not page.locator('#compose').is_visible() and not page.locator('#hinge').is_visible()
    page.pdf(path=out/'folio.pdf',prefer_css_page_size=True,display_header_footer=False)
    assert not errors, errors
    print(json.dumps({'chromium':b.version,'desktop':[1360,900],'mobile':[390,844],
          'serving':'loopback :0','tests':['regenerate','restore bookmark','different ending','download','random seed','bad bookmark','print','narrow viewport'],
          'page_errors':errors},ensure_ascii=False))
    b.close()
