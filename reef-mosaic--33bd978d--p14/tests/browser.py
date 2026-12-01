"""Exercise a real local HTTP game in Chromium. Pass --capture to replace the screenshots."""
import argparse, contextlib, functools, http.server, json, pathlib, shutil, tempfile, threading
from playwright.sync_api import expect, sync_playwright

root = pathlib.Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('--capture',action='store_true')
args = parser.parse_args()
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args): pass

with tempfile.TemporaryDirectory() as temp, contextlib.ExitStack() as stack:
    server = stack.enter_context(http.server.ThreadingHTTPServer(('127.0.0.1',0), functools.partial(Quiet,directory=root)))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    stack.callback(server.shutdown)
    url = f'http://127.0.0.1:{server.server_port}/'
    pw = stack.enter_context(sync_playwright())
    browser = pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
    stack.callback(browser.close)
    page = browser.new_page(viewport={'width':1240,'height':850}, device_scale_factor=1)
    errors=[]
    page.on('pageerror',lambda error: errors.append(str(error)))
    page.goto(url)
    page.locator('.map-edge').first.wait_for()
    def shot(name):
        if args.capture: page.screenshot(path=str(root/'evidence'/name),full_page=True)
    def storage(): return page.evaluate("JSON.parse(localStorage.getItem('reef-mosaic.save.v1'))")
    def start(board='shoal',mode='duo',first='0'):
        page.locator('#new').click()
        page.locator('#board-choice').select_option(board)
        page.locator('#mode-choice').select_option(mode)
        page.locator('#first-choice').select_option(first)
        page.locator('#setup .primary').click()
    def keyboard_first():
        edge=page.locator('.map-edge[tabindex="0"]')
        edge.focus()
        page.keyboard.press('ArrowRight')
        page.keyboard.press('Enter')
    shot('desktop-final.png')
    # A keyboard move and a real CPU reply followed by a hard refresh.
    keyboard_first()
    page.wait_for_function("JSON.parse(localStorage.getItem('reef-mosaic.save.v1')).moves.length === 2")
    saved=storage()
    page.reload()
    assert storage()==saved
    page.locator('#rules').click()
    assert page.locator('#rules-box').is_visible()
    page.keyboard.press('Escape')
    start()
    # Use equal information for both local players. Click each selected SVG line through its midpoint.
    sequence=page.evaluate("""async () => {
      const e=await import('./engine.mjs'),b=e.BOARDS[0],ids=[];let s=e.initial(b);
      while(!s.done){const n=e.suggest(b,s);ids.push(n);s=e.place(b,s,n);}
      return ids;
    }""")
    capture_seen=False
    route_seen=False
    for i,n in enumerate(sequence):
        e=page.locator(f'.map-edge[data-edge="{n}"] .hit')
        midpoint=e.evaluate("""el => {const m=el.getScreenCTM();const p=new DOMPoint((el.x1.baseVal.value+el.x2.baseVal.value)/2,(el.y1.baseVal.value+el.y2.baseVal.value)/2).matrixTransform(m);return [p.x,p.y];}""")
        page.mouse.click(*midpoint)
        page.wait_for_function("count => JSON.parse(localStorage.getItem('reef-mosaic.save.v1')).moves.length === count", arg=i+1)
        if '共得' in page.locator('#report').inner_text() and not capture_seen:
            capture_seen=True

        if not route_seen and '、' in page.locator('#report').inner_text():
            capture=page.evaluate("""async () => {
              const e=await import('./engine.mjs'),{board:b,state:s}=e.unpack(JSON.parse(localStorage.getItem('reef-mosaic.save.v1')));
              const m=s.moves.at(-1);return m.captured.find(i=>!b.edges[m.edge].faces.includes(i));
            }""")
            if capture is not None:
                shot('capture-final.png')
                page.locator('#route-box summary').click()
                page.locator('#pool-choice').select_option(str(capture))
                assert page.locator('.route-overlay [data-cut]').count()==1
                assert '封闭前' in page.locator('#route-text').inner_text()
                shot('route-final.png')
                page.locator('#route-box summary').click()
                route_seen=True
    assert capture_seen and route_seen
    assert page.locator('#s0').inner_text()=='10' and page.locator('#s1').inner_text()=='9'
    assert '胜' in page.locator('#turn').inner_text()
    page.locator('#history').click()
    page.locator('#timeline').fill('0')
    assert page.locator('#s0').inner_text()=='0' and page.locator('#s1').inner_text()=='0'
    page.locator('#next').click()
    assert page.locator('#counter').inner_text().startswith('1 /')
    page.locator('#live').click()
    page.locator('#files').click()
    with page.expect_download() as dl: page.locator('#download').click()
    file=pathlib.Path(temp)/'match.json'
    dl.value.save_as(file)
    final=json.loads(file.read_text())
    assert final==storage()
    if args.capture: (root/'evidence'/'match.json').write_text(file.read_text())
    page.locator('#upload').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':b'{"format":2}'})
    expect(page.locator('#file-status')).to_contain_text('导入失败')
    assert storage()==final
    page.keyboard.press('Escape')
    start('caldera',first='1')
    assert page.locator('#map-title').inner_text()=='环礁之眼'
    page.locator('#files').click()
    page.locator('#upload').set_input_files(str(file))
    page.locator('#file-box').wait_for(state='hidden')
    assert storage()==final
    phone=browser.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,device_scale_factor=1)
    page=phone.new_page()
    page.on('pageerror',lambda error: errors.append(str(error)))
    page.goto(url)
    start('strait')
    page.locator('#place').tap()
    assert len(storage()['moves'])==1
    assert page.evaluate("document.documentElement.scrollWidth===innerWidth")
    shot('mobile-final.png')
    assert not errors,errors
    print('Chromium passed: keyboard, AI reply, reload, local full game 10:9, SVG hit targets, replay to 0, export/import, bad file preservation, 390px touch, no overflow or page errors.')
