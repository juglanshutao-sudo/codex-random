"""Browser smoke test. Run from project root. Records three screenshots in evidence/."""
import json
import tempfile
import functools
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass
server = ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=str(root)))
threading.Thread(target=server.serve_forever, daemon=True).start()
url = f"http://127.0.0.1:{server.server_port}/"
out = root / "evidence"
out.mkdir(exist_ok=True)

with sync_playwright() as pw, tempfile.TemporaryDirectory() as tmp:
    b = pw.chromium.launch(executable_path='/usr/bin/chromium',
                           args=['--no-sandbox','--disable-dev-shm-usage'])
    desktop = b.new_context(viewport={"width":1280,"height":900}, reduced_motion='reduce')
    p = desktop.new_page()
    errors = []
    p.on("pageerror", lambda exc: errors.append(str(exc)))
    p.goto(url)
    p.evaluate("document.fonts.ready")
    p.screenshot(path=str(out / 'desktop.png'))
    assert p.locator('#frames button').count() == 12
    p.get_by_role("button",name="选择第 3 帧",exact=True).click()
    p.locator('#layers').select_option('4')
    p.locator('#draw').focus()
    p.keyboard.press(']')
    p.keyboard.press('ArrowRight')
    p.locator('#point').click()
    p.get_by_role('button',name="用墨：松青").click()
    p.locator('#dup').click()
    p.locator('#title').fill('Twelve & One')
    p.locator('#title').press('Enter')
    assert p.locator('#frames button').count() == 13
    with p.expect_download() as down:
        p.locator('#save').click()
    f = Path(tmp) / 'own-score.json'
    down.value.save_as(f)
    score = json.loads(f.read_text())
    assert score['title'] == 'Twelve & One'
    assert len(score['frames'][2][4]['points']) == 10
    assert score['frames'][2][4]['ink'] == 'pine'
    assert score['frames'][2][4]['points'][1][0] == 38
    assert score['frames'][2] == score['frames'][3]
    p.reload()
    assert p.locator('#title').input_value() == 'Twelve & One'
    p.once('dialog', lambda d:d.accept())
    p.locator('#new').click()
    assert p.locator('#frames button').count() == 6
    p.locator('#add').click()
    assert '松青' in p.locator('#layers').inner_text()
    p.locator('#file').set_input_files(str(f))
    p.wait_for_function("document.getElementById('title').value==='Twelve & One'")
    bad = Path(tmp)/'bad.json'
    bad.write_text('{"frames":[]}')
    p.locator('#file').set_input_files(str(bad))
    p.wait_for_function("document.getElementById('status').textContent.includes('打开失败')")
    assert p.locator('#title').input_value() == 'Twelve & One'
    for button, expected in [('print','width="210mm"'),('film','attributeName="opacity"')]:
        with p.expect_download() as down:
            p.locator('#'+button).click()
        assert expected in Path(down.value.path()).read_text()
    p.locator('#mirrorTab').click()
    p.locator('#frames button').nth(2).click()
    p.locator('#layers').select_option('4')
    p.screenshot(path=str(out / 'edited-mirror.png'))
    p.locator('#play').click()
    p.wait_for_function("document.getElementById('current').textContent !== '03 / 13'")
    p.locator('#play').click()
    p.goto(url+'examples/mirror.svg')
    for t in range(12):
        on = p.evaluate("""(i)=>{const s=document.documentElement;s.pauseAnimations();s.setCurrentTime((i+.25)/8);return [...document.querySelectorAll('[data-sample]')].filter(g=>+getComputedStyle(g).opacity>.9).map(g=>+g.dataset.sample)}""",t)
        assert on == [t], (t,on)
    print("Desktop: keyboard vertex edit, insert vertex, recolour, duplicate, save, reload, new, reopen, invalid-file recovery, both exports, playback verified.")
    print("Standalone animated SVG: 12/12 unique visible exposures at the expected times.")
    mobile = b.new_context(viewport={'width':390,'height':844}, is_mobile=True, has_touch=True, device_scale_factor=1)
    m = mobile.new_page()
    m.goto(url)
    m.evaluate("document.fonts.ready")
    m.screenshot(path=str(out/'mobile.png'))
    assert m.evaluate("document.documentElement.scrollWidth===innerWidth")
    m.locator('#layers').select_option('4')
    # A touch drag on the selected vertex modifies the saved vector coordinate.
    a = m.locator('#draw [data-vertex="0"] circle').last.bounding_box()
    x, y = a['x']+a['width']/2, a['y']+a['height']/2
    client = mobile.new_cdp_session(m)
    for kind,pts in [('touchStart',[{'x':x,'y':y}]),('touchMove',[{'x':x+18,'y':y-8}]),('touchEnd',[])]:
        client.send('Input.dispatchTouchEvent',{'type':kind,'touchPoints':pts})
    got = m.evaluate("JSON.parse(localStorage.getItem('paper-eclipse-studio/score/1')).frames[0][4].points[0]")
    assert got != [29,52], got
    assert not errors, errors
    print(f"390×844: no width overflow; touch drag moved [29, 52] to {got}; no desktop page errors.")
    b.close()
