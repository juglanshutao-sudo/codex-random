"""Open a running project, exercise real inputs, capture desktop/mobile evidence."""
import json
import os
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
URL = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:3610'
WITNESSES = json.loads((ROOT/'tests/witnesses.json').read_text())
OUT = Path(os.environ.get('CUSHION_EVIDENCE', ROOT/'evidence/v3'))
OUT.mkdir(parents=True,exist_ok=True)

def sliders(page, angle, power):
    for name, value, low, high in [('angle',angle,0,359),('power',power,1,100)]:
        slider = page.locator('#'+name)
        current = int(slider.input_value())
        if abs(value-current) > min(value-low,high-value)+1:
            if value-low < high-value:
                slider.press('Home')
                current = low
            else:
                slider.press('End')
                current = high
        slider.focus()
        for _ in range(abs(value-current)):
            page.keyboard.press('ArrowRight' if value>current else 'ArrowLeft')
        assert int(slider.input_value()) == value

def shoot(page):
    page.locator('#shoot').click()
    page.wait_for_function("document.querySelector('#live').textContent.indexOf('可回放')>=0 || document.querySelector('#live').textContent.includes('已停稳')")
def board_point(page,x,y):
    return page.locator('#table').evaluate('(svg,p)=>{const q=new DOMPoint(...p).matrixTransform(svg.getScreenCTM());return [q.x,q.y]}',[x,y])
def pointer_angle(page,x,y):
    sx,sy=board_point(page,116,290)
    ex,ey=board_point(page,x,y)
    page.mouse.move(sx,sy);page.mouse.down();page.mouse.move(ex,ey,steps=6);page.mouse.up()

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox','--disable-dev-shm-usage'])
    ctx=browser.new_context(viewport={'width':1280,'height':900},reduced_motion='reduce',accept_downloads=True)
    p=ctx.new_page()
    errors=[]
    p.on('pageerror',lambda exc: errors.append(str(exc)))
    p.goto(URL);expect(p.locator('#level-name')).to_have_text('开球线')
    p.screenshot(path=OUT/'desktop.png',full_page=True)
    p.locator('#guide').click();expect(p.locator('#rules')).to_be_visible();p.keyboard.press('Escape')
    pointer_angle(p,335,219)
    assert int(p.locator('#angle').input_value())==18
    p.locator('#table').press('ArrowLeft');expect(p.locator('#angle-out')).to_have_text('19°')
    p.locator('#table').press('ArrowRight');p.locator('#table').press('Space')
    expect(p.locator('#result-title')).to_contain_text('清台成功')
    p.reload();expect(p.locator('#result-title')).to_contain_text('清台成功')
    p.locator('summary').click();p.locator('#replay').click();expect(p.locator('#live')).to_contain_text('回放结束')
    with p.expect_download() as download:
        p.locator('#export').click()
    exported=Path(download.value.path()).read_bytes()
    assert json.loads(exported)['shots']==WITNESSES[0]
    p.locator('#reset').click()
    expect(p.locator('#remaining')).to_have_text('3')
    p.locator('#file').set_input_files({'name':'broken.json','mimeType':'application/json','buffer':b'{"format":"oops"}'})
    expect(p.locator('#file-status')).to_contain_text('读入失败')
    p.locator('#file').set_input_files({'name':'carom.json','mimeType':'application/json','buffer':exported})
    expect(p.locator('#result-title')).to_contain_text('清台成功')
    p.locator('summary').click()
    for i,run in enumerate(WITNESSES[1:],1):
        p.locator('#result-action').click()
        for s in run:
            sliders(p,s['angle'],s['power']);shoot(p)
        expect(p.locator('#result-title')).to_contain_text('五台全清' if i==4 else '清台成功')
    expect(p.locator('#tally')).to_have_text('5 / 5 已清台')
    p.screenshot(path=OUT/'finale.png',full_page=True)
    p.reload();expect(p.locator('#tally')).to_have_text('5 / 5 已清台')
    # Level 3 starts with a hazard directly east of its tee.
    p.locator('[data-index="2"]').click();p.locator('#reset').click()
    sliders(p,0,60);shoot(p);expect(p.locator('#result-title')).to_have_text('落入陷阱')
    p.locator('#result-action').click();expect(p.locator('#remaining')).to_have_text('3')
    sliders(p,270,1)
    for _ in range(3):shoot(p)
    expect(p.locator('#result-title')).to_have_text('杆数用完')
    assert not errors,errors
    print('桌面 1280×900：拖动、键盘方向/空格、五关标准杆、结局、回放、重开、陷阱、耗尽、导出读回、损坏杆谱、刷新恢复均通过')
    mobile=browser.new_context(viewport={'width':390,'height':844},device_scale_factor=1,is_mobile=True,has_touch=True,reduced_motion='reduce')
    m=mobile.new_page();m.goto(URL);expect(m.locator('#level-name')).to_have_text('开球线')
    m.screenshot(path=OUT/'mobile.png',full_page=True)
    assert m.evaluate('document.documentElement.scrollWidth<=innerWidth')
    expect(m.locator('.legend')).to_contain_text('待命中靶')
    assert m.locator('.target-number').nth(1).bounding_box()['height'] >= 13
    assert m.locator('.future-frame').bounding_box()['width'] >= 19
    assert m.locator('.scorecard').bounding_box()['y'] < m.locator('#note').bounding_box()['y']
    cdp=mobile.new_cdp_session(m)
    sx,sy=board_point(m,300,290)
    ex,ey=board_point(m,335,219)
    for event,pts in [('touchStart',[{'x':sx,'y':sy}]),('touchMove',[{'x':ex,'y':ey}]),('touchEnd',[])]:
        cdp.send('Input.dispatchTouchEvent',{'type':event,'touchPoints':pts})
        if event=='touchStart': expect(m.locator('#angle-out')).to_have_text('0°')
    expect(m.locator('#angle-out')).to_have_text('18°')
    m.locator('#shoot').tap();expect(m.locator('#result-title')).to_contain_text('清台成功')
    m.locator('#result-action').tap();expect(m.locator('#level-name')).to_have_text('上库折返')
    m.screenshot(path=OUT/'mobile-bank.png',full_page=True)
    m.reload();expect(m.locator('#level-name')).to_have_text('上库折返')
    print('手机 390×844：触屏拖动、出杆、胜利、换台、重载成功，无横向溢出')
    browser.close()
