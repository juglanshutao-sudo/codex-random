"""Reproduce referee geometry and V3 editing with Chromium and local static resources."""
from pathlib import Path
import json
import os
from urllib.parse import urlsplit,unquote
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[1]
url='http://cutboard.test/'
def route(r):
    rel=unquote(urlsplit(r.request.url).path.lstrip('/')) or 'index.html'
    file=root/rel
    if file.is_file():
        r.fulfill(path=file,content_type='text/javascript' if file.suffix=='.mjs' else None)
    else:
        r.fulfill(status=404,body='Not found')
def near_case(p):
    p.goto(url)
    p.locator('.shot').first.wait_for()
    scene=p.evaluate("""async()=>{const m=await import('./model.mjs');let d=m.sample();
        d.shots[0]={...d.shots[0],a:{x:40,y:30},b:{x:60,y:30},c:{x:50,y:31},aim:'both',lens:32};
        return d;}""")
    p.locator('#file').set_input_files({'name':'near.axis.json','mimeType':'application/json','buffer':json.dumps(scene).encode()})
    p.wait_for_function("document.querySelector('#cutTitle').textContent==='轴上机位'")
    assert '重合' not in p.locator('#detail').inner_text()
    assert 'A、B 头部中心在画外' in p.locator('#order').inner_text()
    assert '右手为＋侧' in p.locator('.axis-key').inner_text()
    with p.expect_download() as d:
        p.locator('#export').click()
    html=Path(d.value.path()).read_text()
    assert 'A、B 头部中心在画外' in html
    p.screenshot(path=root/'evidence/v2-mobile-near.png',full_page=True)
    print('V2 Chromium near-axis fixture:', p.locator('#detail').inner_text(),p.locator('#order').inner_text(),'; HTML includes the same evidence; mobile directed axis key present.')
def bridge_case(p,phone=False):
    p.goto(url)
    p.locator('.shot').first.wait_for()
    action='tap' if phone else 'click'
    def hit(selector):
        getattr(p.locator(selector),action)()
    hit('[data-shot="2"]')
    assert p.locator('#cutTitle').inner_text()=='机位过轴'
    hit('#compare summary')
    p.locator('#pairFrames figure').first.wait_for()
    assert p.locator('#pairFrames figure').count()==2
    assert '看向画右' in p.locator('#pairFrames').inner_text()
    p.locator('#compare').scroll_into_view_if_needed()
    if not phone:
        p.screenshot(path=root/'evidence/v3-desktop-compare.png')
    hit('#bridge')
    assert p.locator('.shot').count()==4 and p.locator('#cutTitle').inner_text()=='轴上机位'
    assert p.locator('#seconds').input_value()=='2' and not p.locator('#reset').is_checked()
    hit('[data-shot="3"]')
    assert p.locator('#cutTitle').inner_text()=='轴上后重建'
    assert '背向镜头' in p.locator('#pairFrames').inner_text()
    if phone:
        p.locator('#compare').scroll_into_view_if_needed()
        assert p.evaluate('document.documentElement.scrollWidth===window.innerWidth')
        p.locator('#compare').screenshot(path=root/'evidence/v3-mobile-bridge.png')
    else:
        hit('[data-shot="0"]')
        assert p.locator('#compare').is_hidden()
        hit('[data-shot="3"]')
        with p.expect_download() as pending:
            hit('#export')
        pending.value.save_as(root/'examples/neutral-bridge.storyboard.html')
        with p.expect_download() as pending:
            hit('#save')
        pending.value.save_as(root/'examples/neutral-bridge.axis.json')
        expected=json.loads((root/'examples/neutral-bridge.axis.json').read_text())
        hit('#remove')
        assert p.locator('.shot').count()==3
        p.locator('#file').set_input_files(root/'examples/neutral-bridge.storyboard.html')
        p.wait_for_function("document.querySelectorAll('.shot').length===4")
        assert json.loads(p.evaluate("localStorage.getItem('axis-cutboard.v1')"))==expected
        p.reload()
        hit('[data-shot="3"]')
        assert p.locator('#cutTitle').inner_text()=='轴上后重建'
        p.clock.install()
        hit('#play')
        for idx,sec in [(1,3),(2,2),(3,2)]:
            p.clock.run_for(sec*1000+10)
            assert p.locator('[aria-current=true]').get_attribute('data-shot')==str(idx)
        assert p.locator('#cutTitle').inner_text()=='轴上后重建'
        p.clock.run_for(3010)
        assert '播放预演' in p.locator('#play').inner_text()
    print('V3', '390×844 touchscreen' if phone else '1440×1000 desktop', 'compare → insert actual shot → neutral → rebuild PASS.')
def main():
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox','--disable-dev-shm-usage'])
        print('Chromium',b.version)
        ctx=b.new_context(viewport={'width':390,'height':844},has_touch=True,is_mobile=True,accept_downloads=True)
        ctx.route(url+'**',route)
        near_case(ctx.new_page())
        for phone in [False,True]:
            scene=b.new_context(viewport={'width':390 if phone else 1440,'height':844 if phone else 1000},has_touch=phone,is_mobile=phone,accept_downloads=True)
            scene.route(url+'**',route)
            bridge_case(scene.new_page(),phone)
            scene.close()
        b.close()
if __name__=='__main__':
    main()
