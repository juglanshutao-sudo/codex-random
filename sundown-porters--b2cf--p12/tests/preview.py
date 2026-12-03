"""Compare keyboard/touch trials to committed moves and a downloaded action sheet."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import shutil
import sys
from playwright.sync_api import sync_playwright

url=sys.argv[1] if len(sys.argv)>1 else 'http://127.0.0.1:8712/'
out=Path(sys.argv[2]) if len(sys.argv)>2 else None
if out:out.mkdir(exist_ok=True,parents=True)
errors=[]
def storage(p):
    return p.evaluate("localStorage.getItem('sundown-porters-campaign-1')")
def has(p,id,text):
    actual=p.locator('#'+id).inner_text()
    assert text in actual,(id,text,actual)
    return actual
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
    desktop=b.new_page(viewport={'width':1360,'height':930})
    desktop.on('pageerror',lambda e:errors.append(str(e)))
    desktop.goto(url);desktop.locator('#scene').focus()
    for key in ['ArrowRight','ArrowRight']:desktop.keyboard.press(key)
    baseline=storage(desktop)
    for key in ['p','Space']:desktop.keyboard.press(key)
    late=has(desktop,'trialDetails','从 D4 落到 D4 · 验影：南 石柱2 → 西南 无遮阴')
    has(desktop,'trialVerdict','下拍曝光')
    assert storage(desktop)==baseline
    if out:desktop.screenshot(path=out/'trial-exposure.png')
    desktop.keyboard.press('Escape')
    assert not desktop.locator('#trialPanel').is_visible() and storage(desktop)==baseline
    for key in ['p','Space','Enter']:desktop.keyboard.press(key)
    actual=has(desktop,'message','第 03 拍回执 · D4 · 南 石柱2 → 西南 无遮阴')
    has(desktop,'message','下拍曝光')
    desktop.locator('#undo').click()
    assert storage(desktop)==baseline
    desktop.locator('#yards').select_option('3')
    baseline=storage(desktop);desktop.locator('#scene').focus()
    for key in ['p','ArrowUp']:desktop.keyboard.press(key)
    has(desktop,'trialVerdict','受阻')
    assert desktop.locator('#commitTrial').is_disabled()
    desktop.keyboard.press('Enter')
    assert storage(desktop)==baseline
    desktop.keyboard.press('Escape')
    desktop.keyboard.press('ArrowUp')
    has(desktop,'message','未消耗拍数')
    assert storage(desktop)==baseline
    touch=b.new_page(viewport={'width':390,'height':844},has_touch=True,is_mobile=True,locale='zh-CN')
    touch.on('pageerror',lambda e:errors.append(str(e)))
    touch.goto(url)
    touch.locator('#yards').select_option('3')
    for a in 'WD':touch.locator('[data-act='+a+']').tap()
    baseline=storage(touch)
    touch.locator('#trialToggle').tap()
    # Third column, fourth row (C4); enter via live board hit-testing on a touch viewport.
    board=touch.locator('#scene')
    bounds=board.bounding_box()
    touch.touchscreen.tap(bounds['x']+bounds['width']*(75+2.5*90)/780,bounds['y']+bounds['height']*(95+3.5*55)/430)
    push=has(touch,'trialDetails','从 B4 落到 C4 · 按推后柱位验影：西北 石柱3 → 北 石柱5')
    route=has(touch,'postRoute','轨柱1：推前 C4 → 推后 D4')
    has(touch,'trialVerdict','安全')
    has(touch,'forecast','预演 · 落点 C4 · 西北 石柱3 → 北 石柱5 · 安全')
    has(touch,'mapState','推后柱位')
    after_pixels=board.screenshot()
    if out:touch.screenshot(path=out/'trial-push-after.png',full_page=True)
    touch.locator('#geometry').tap()
    has(touch,'mapState','推前柱位')
    before_pixels=board.screenshot()
    assert before_pixels!=after_pixels and storage(touch)==baseline
    if out:touch.screenshot(path=out/'trial-push-before.png',full_page=True)
    touch.locator('#cancelTrial').tap()
    assert storage(touch)==baseline
    touch.locator('#trialToggle').tap()
    touch.locator('[data-act=R]').tap()
    touch.reload()
    assert storage(touch)==baseline and not touch.locator('#trialPanel').is_visible()
    touch.locator('#trialToggle').tap()
    touch.locator('[data-act=R]').tap()
    touch.locator('#commitTrial').tap()
    sent=has(touch,'message','第 03 拍回执 · C4 · 西北 石柱3 → 北 石柱5')
    assert json.loads(storage(touch))['paths'][3]=='WDR'
    touch.locator('#logBtn').tap()
    has(touch,'frameText','西北 石柱3 → 北 石柱5')
    with touch.expect_download() as d:touch.locator('#download').tap()
    with TemporaryDirectory() as tmp:
        f=Path(tmp)/'route.json';d.value.save_as(f)
        data=json.loads(f.read_text())
        frame=data['frames'][-1]
        assert data['actions']=='WDR' and frame['pushed']==0 and frame['after']['posts'][0]==24
        assert frame['nowShade']==[2] and frame['nextShade']==[4]
        if out:(out/'trial-committed-route.json').write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n')
    touch.locator('#log .close').tap()
    assert touch.evaluate('innerWidth===document.documentElement.scrollWidth')
    b.close()
assert not errors,errors
receipt={'desktop':{'preview':late,'commit':actual,'cancelAndUndoRestoreState':True,'blockedPreservesState':True},
         'touch':{'viewport':[390,844],'preview':push,'oldAndNewColumn':route,'commit':sent,'beforeAfterImageDiffer':True,
                  'cancelAndReloadPreserveState':True,'downloadedActions':data['actions'],'horizontalOverflow':False},'pageErrors':errors}
if out:(out/'preview.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(receipt,ensure_ascii=False))
