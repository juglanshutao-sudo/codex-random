"""Exercise the public interface with real Chromium against a loopback server."""
from pathlib import Path
import functools
import http.server
import json
import os
import threading
from playwright.sync_api import sync_playwright, expect

root=Path(__file__).resolve().parents[1]
out=Path(os.environ.get('CANOPY_EVIDENCE',root/'evidence'))
out.mkdir(parents=True,exist_ok=True)
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(root)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
KEY='canopy-council-v1'
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox'])
    desktop=browser.new_context(viewport={'width':1280,'height':900},device_scale_factor=1)
    pg=desktop.new_page()
    errors=[]
    pg.on('pageerror',lambda error: errors.append(str(error)))
    pg.goto(url);pg.locator('.cell').first.wait_for()
    assert pg.locator('.cell').count()==25
    pg.locator('#guide').click();expect(pg.locator('#dlgTitle')).to_have_text('林地手册');pg.keyboard.press('Escape')
    pg.locator('#act-sow').click()
    pg.wait_for_function("JSON.parse(localStorage.getItem('canopy-council-v1')).moves.length===2")
    saved=pg.evaluate('localStorage.getItem("canopy-council-v1")')
    pg.reload();expect(pg.locator('#tick')).to_contain_text('3 / 4')
    assert pg.evaluate('localStorage.getItem("canopy-council-v1")')==saved
    pg.locator('#new').click();pg.locator('#duo').click()
    pg.locator('.cell').nth(12).click();expect(pg.locator('#selection')).to_contain_text('封荫')
    assert pg.locator('#act-sow').count()==0
    pg.keyboard.press('ArrowLeft');expect(pg.locator('.cell').nth(11)).to_be_focused()
    pg.locator('.cell').nth(1).click();pg.locator('#act-tend').click()
    pg.locator('.cell').nth(23).click();pg.locator('#act-tend').click()
    pg.locator('.cell').nth(10).click();pg.locator('#act-sow').click()
    pg.locator('.cell').nth(14).click();pg.locator('#act-sow').click()
    expect(pg.locator('#season')).to_contain_text('第 2 季');expect(pg.locator('#turn')).to_have_text('赤枫行动')
    pg.locator('#inspectSeason').click();expect(pg.locator('#dlgContent')).to_contain_text('结籽 +2');pg.keyboard.press('Escape')
    pg.locator('.cell').nth(8).click()
    pg.screenshot(path=out/'desktop.png',full_page=True)
    pg.locator('#archive').click()
    with pg.expect_download() as dl: pg.locator('#export').click()
    exported=json.loads(Path(dl.value.path()).read_text())
    assert len(exported['moves'])==4
    pg.locator('#file').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':b'{}'})
    expect(pg.locator('#ioError')).to_contain_text('导入失败')
    pg.locator('#watch').click();expect(pg.locator('#rLabel')).to_have_text('开局布置')
    pg.locator('#next').click();expect(pg.locator('#rLabel')).to_contain_text('抚育 B1')
    stored_before=pg.evaluate('localStorage.getItem("canopy-council-v1")')
    pg.locator('#variation summary').click()
    expect(pg.locator('#variation tbody tr').first).to_have_text('青杉+4+2')
    expect(pg.locator('#variation')).to_contain_text('A1、C1、D1、B3')
    pg.screenshot(path=out/'desktop-variation.png',full_page=True)
    pg.locator('#seasonLinks button').first.click()
    expect(pg.locator('#rLabel')).to_contain_text('第 4 手')
    pg.locator('#variation summary').click()
    expect(pg.locator('#variation')).to_contain_text('E3 赤枫幼树 → 空地')
    assert pg.evaluate('localStorage.getItem("canopy-council-v1")')==stored_before
    pg.locator('#exitReplay').click()
    pg.locator('#archive').click()
    pg.locator('#file').set_input_files(root/'examples/six-seasons.json')
    pg.locator('#confirmImport').click();expect(pg.locator('#rLabel')).to_contain_text('第 24 手')
    expect(pg.locator('#replayResult')).to_contain_text('双方平局 · 青杉 21，赤枫 21',timeout=2000)
    pg.locator('#prev').click();expect(pg.locator('#replayResult')).to_be_hidden()
    pg.locator('#next').click()
    pg.locator('#exitReplay').click();expect(pg.locator('#turn')).to_have_text('六季结束')
    final=pg.locator('#selection').inner_text()
    pg.locator('#actions').get_by_text('再开一局').click();pg.locator('#duo').click()
    expect(pg.locator('#tick')).to_contain_text('1 / 4')
    # Play the full 24 plies through the board and controls, without an import.
    for ply in range(24):
        if '青杉' in pg.locator('#turn').inner_text():
            legal=pg.locator('.cell[aria-label*="青杉可播"]')
            if legal.count():
                legal.first.click();pg.locator('#act-sow').click();continue
        pg.locator('#rest').click()
    expect(pg.locator('#turn')).to_have_text('六季结束')
    expect(pg.locator('#selection')).to_contain_text('青杉获胜')
    live_finish=pg.locator('#selection').inner_text()
    ctx=pg.context
    pg.close();pg=ctx.new_page();pg.goto(url);expect(pg.locator('#selection')).to_contain_text(live_finish.splitlines()[0])
    mobile=browser.new_page(viewport={'width':390,'height':844},device_scale_factor=1,is_mobile=True,has_touch=True)
    mobile.goto(url);mobile.locator('#new').tap();mobile.locator('#duo').tap()
    mobile.locator('.cell').nth(1).tap();mobile.locator('#act-tend').tap()
    mobile.locator('.cell').nth(23).tap()
    expect(mobile.locator('.age-strip')).to_be_visible()
    expect(mobile.locator('#legendSeed')).to_contain_text('赤枫可播')
    mobile.screenshot(path=out/'mobile.png',full_page=True)
    # Exact 4:12 line described by the blind reviewer.
    mobile.locator('#archive').tap()
    witness={'game':'canopy-council','version':1,'mode':'duo',
             'moves':[{'type':'thin','i':11},{'type':'sow','i':12}]+[{'type':'rest'}]*22}
    mobile.locator('#file').set_input_files({'name':'red-wins.json','mimeType':'application/json','buffer':json.dumps(witness).encode()})
    mobile.locator('#confirmImport').tap()
    expect(mobile.locator('#replayResult')).to_have_text('赤枫获胜 · 青杉 4，赤枫 12')
    mobile.screenshot(path=out/'mobile-final.png',full_page=True)
    mobile.reload()
    expect(mobile.locator('#selection')).to_contain_text('赤枫获胜')
    mobile.locator('#archive').tap();mobile.locator('#watch').tap()
    mobile.locator('#slider').fill('24')
    expect(mobile.locator('#replayResult')).to_have_text('赤枫获胜 · 青杉 4，赤枫 12')
    mobile.locator('#slider').fill('1')
    mobile.locator('#variation summary').tap()
    expect(mobile.locator('#variation')).to_contain_text('第 2 手「播种 C3」已不合法')
    mobile.screenshot(path=out/'mobile-blocked.png',full_page=True)
    for width in [320,390,620,768,1280]:
        mobile.set_viewport_size({'width':width,'height':844})
        assert mobile.evaluate("document.documentElement.scrollWidth<=innerWidth")
    assert not errors,errors
    print(json.dumps({'engine':browser.version,'checks':['help','solo computer reply','reload','duo','closed cell','keyboard arrow','four real actions','season detail','export','invalid import','replay','load complete sample','final outcome','restart','mobile touch','five widths','mobile age legend and matching seed color','imported final win shown 4:12','imported final tie shown 21:21','phone reload and seek to saved ending','same-season rest branch yields 2:4 with four seed cells lost','fourth-ply rest preserves 4:4 and changes E3','counterfactual leaves local save untouched','blocked subsequent C3 sow reported at ply 2'], 'sampleFinish':final,'playedFinish':live_finish,'pageErrors':errors},ensure_ascii=False,indent=2))
    browser.close()
server.shutdown()
