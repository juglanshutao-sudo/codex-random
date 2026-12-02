"""Run with Python Playwright and Chromium. Screenshots are from live interactions."""
from pathlib import Path
import base64, json, os, shutil, tempfile, threading
import xml.etree.ElementTree as E
import fitz
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from playwright.sync_api import sync_playwright

base = Path(__file__).resolve().parent
out = base/'evidence'
errors = []
class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args): pass
with ThreadingHTTPServer(('127.0.0.1',0),partial(QuietHandler,directory=str(base))) as server, sync_playwright() as pw, tempfile.TemporaryDirectory() as scratch:
    threading.Thread(target=server.serve_forever,daemon=True).start()
    url=f'http://127.0.0.1:{server.server_port}/' 
    b = pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium'), args=['--no-sandbox'])
    page = b.new_page(viewport={'width': 1280,'height': 930}, device_scale_factor=1)
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.goto(url)
    page.wait_for_function("document.querySelector('#egg').width > 300")
    page.screenshot(path=out/'desktop.png')
    page.get_by_role('button',name='以靛青绘制').click()
    chart = page.locator('#map')
    chart.focus(); page.keyboard.press('ArrowRight');page.keyboard.press('Space')
    assert page.locator('#undo').is_enabled()
    expected = json.loads(page.evaluate("localStorage.getItem('wax-ova-draft')"))
    page.reload();page.wait_for_function("document.querySelector('#egg').width>300")
    with page.expect_download() as downloading: page.locator('#save').click()
    saved = Path(scratch)/'design.json';downloading.value.save_as(saved)
    assert json.loads(saved.read_text())==expected
    page.locator('#sample').select_option('3')
    page.locator('#file').set_input_files(saved)
    page.wait_for_function("document.querySelector('#title').textContent==='织日花冠'")
    page.locator('#derive').click()
    page.locator('#filter').select_option('new')
    assert '新增蜡' in page.locator('#metric').inner_text()
    page.locator('#next').click();page.locator('#filter').select_option('all')
    page.locator('#next').click();page.screenshot(path=out/'layers.png')
    page.locator('#next').click();page.locator('#next').click()
    assert '100.00%' in page.locator('#metric').inner_text()
    with page.expect_download() as exporting: page.locator('#export').click()
    svg=Path(scratch)/'proof.svg';exporting.value.save_as(svg)
    root=E.parse(svg).getroot()
    assert root.attrib['width']=='297mm'
    ns={'s':'http://www.w3.org/2000/svg'}
    overview=root.findall('.//s:g[@data-pass]',ns)
    assert len(overview)==4
    page.locator('.printsettings summary').click()
    width=page.locator('#printWidth')
    page.locator('#printLayer').select_option('0')
    width.fill('241');page.locator('#export').click()
    assert not width.evaluate('el=>el.validity.valid') and width.evaluate('el=>el===document.activeElement')
    width.fill('192')
    for k,reference in enumerate(overview):
        page.locator('#printLayer').select_option(str(k))
        with page.expect_download() as single: page.locator('#export').click()
        target=Path(scratch)/single.value.suggested_filename;single.value.save_as(target)
        svg_bytes=target.read_bytes()
        sheet=E.fromstring(svg_bytes)
        [item]=sheet.findall('.//s:g[@data-pass]',ns)
        assert item.get('data-pass')==str(k+1) and item.get('transform')=='translate(52.5 57)'
        assert item.find('s:path',ns).get('d')==reference.find('s:path',ns).get('d')
        corners=item.find('s:g',ns)
        geometry=[mark.get('d') for mark in corners.findall('s:path',ns)]
        assert len(geometry)==4 and corners.find('s:rect',ns).get('width')=='192'
        if k==0: fixed_marks=geometry
        assert geometry==fixed_marks
        if k==2:
            proof_tab=b.new_page()
            proof_tab.route(url+'downloaded.svg',lambda route:route.fulfill(body=svg_bytes,content_type='image/svg+xml'))
            proof_tab.goto(url+'downloaded.svg')
            pdf=proof_tab.pdf(prefer_css_page_size=True,print_background=True)
            with fitz.open(stream=pdf,filetype='pdf') as document:
                assert len(document)==1
                paper_mm=[round(n*25.4/72,2) for n in document[0].rect.br]
                assert abs(paper_mm[0]-297)<.2 and abs(paper_mm[1]-210)<.2
                ruler=[shape['rect'] for shape in document[0].get_drawings() if shape['type']=='s' and shape['rect'].y0>550]
                assert len(ruler)==1
                ruler_mm=round(ruler[0].width*25.4/72,3)
                assert abs(ruler_mm-20)<.05
                document[0].get_pixmap(matrix=fitz.Matrix(1.25,1.25)).save(out/'single-print.png')
            proof_tab.close()
    page.locator('#printLayer').select_option('-1')
    assert width.input_value()=='128' and width.get_attribute('max')=='128'
    before=page.locator('#title').inner_text()
    page.locator('#file').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':b'{}'})
    page.wait_for_function("document.querySelector('#status').textContent.includes('无法打开')")
    assert before==page.locator('#title').inner_text()
    # Repeat the reviewer’s near-complete first pass through normal controls.
    page.locator('#sample').select_option('3')
    page.get_by_role('button',name='以桑墨绘制').click()
    chart.focus();page.keyboard.press('Space')
    pixels=base64.b64decode(json.loads(page.evaluate("localStorage.getItem('wax-ova-draft')"))['pixels'])
    assert pixels.count(4)==32 and pixels.count(0)==73696
    page.locator('#derive').click()
    for view,n in [('all',73696),('new',73696),('bath',32)]:
        page.locator('#filter').select_option(view)
        assert int(page.locator('#metric b').inner_text().replace(',',''))==n
        assert '未封 32 格' in page.locator('#metric small').inner_text()
    page.locator('#layerPane').screenshot(path=out/'remaining.png')
    page.locator('#next').click()
    assert '本轮无需添蜡' in page.locator('#metric small').inner_text()
    page.get_by_role('button',name='揭蜡验色').click()
    assert '73,728 / 73,728' in page.locator('#metric').inner_text()
    mobile=b.new_context(viewport={'width':390,'height':844},device_scale_factor=1,has_touch=True,is_mobile=True)
    mp=mobile.new_page();mp.on('pageerror',lambda e:errors.append(str(e)));mp.goto(url)
    mp.wait_for_function("document.querySelector('#egg').width>300")
    mp.screenshot(path=out/'mobile.png',full_page=True)
    box=mp.locator('#egg').bounding_box()
    mp.touchscreen.tap(box['x']+box['width']*.50,box['y']+box['height']*.5)
    assert mp.locator('#undo').is_enabled()
    mp.locator('#undo').tap();assert mp.locator('#undo').is_disabled()
    mp.locator('#derive').tap();mp.get_by_role('button',name='揭蜡验色').tap()
    assert '100.00%' in mp.locator('#metric').inner_text()
    assert mp.evaluate('document.documentElement.scrollWidth===innerWidth')
    b.close()
assert not errors, errors
print('Desktop 1280 × 930; touch 390 × 844. Input, undo, persist/reopen, bad import, stages, reveal, layout passed.')
print('Blank shell + one Mulberry brush: 73,696 sealed, 32 open. All three views and empty second pass checked.')
print('Four actual 192 mm single-layer downloads: identical origin and corner marks; mask paths match all four overview panels.')
print('Out-of-range input rejected; returning to overview limits width to 128 mm.')
print(f'Chromium {b.version} print PDF: {paper_mm[0]} × {paper_mm[1]} mm, one landscape page; calibration ruler {ruler_mm} mm.')
