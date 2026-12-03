"""Uses installed Playwright and Chromium. Serve the app on a random loopback port."""
from pathlib import Path
import functools, http.server, json, math, os, shutil, subprocess, threading, time
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'evidence'
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args): pass
server = http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(ROOT)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}'
levels=[]
probe="""(() => {
const Native=window.AudioContext;
window.AudioContext=class extends Native {
constructor(...args){super(...args);window.probe=this.createAnalyser();window.probe.fftSize=2048;}
};
const connect=AudioNode.prototype.connect;
AudioNode.prototype.connect=function(dest,...args){
  if(dest instanceof AudioDestinationNode && window.probe && this!==window.probe) connect.call(this,window.probe);
  return connect.call(this,dest,...args);
};
window.readPeak=()=>{if(!window.probe)return 0;const x=new Float32Array(window.probe.fftSize);window.probe.getFloatTimeDomainData(x);return Math.max(...x.map(Math.abs));};
})();"""
def level(p, ms=480):
    results=[]
    until=time.monotonic()+ms/1000
    while time.monotonic()<until:
        results.append(p.evaluate('readPeak()'))
        p.wait_for_timeout(28)
    return max(results)
def saved(p): return p.evaluate("JSON.parse(localStorage.getItem('cue-cut-duet.v1'))")
def download(p,id,path):
    with p.expect_download() as dl: p.locator('#'+id).click()
    dl.value.save_as(str(path))
with sync_playwright() as playwright:
    browser = playwright.chromium.launch(executable_path=os.environ.get('CHROME') or shutil.which('chromium'),args=['--no-sandbox','--autoplay-policy=no-user-gesture-required'])
    ctx=browser.new_context(viewport={'width':1280,'height':900}, device_scale_factor=1, locale='zh-CN',accept_downloads=True)
    ctx.add_init_script(probe); p=ctx.new_page(); errors=[]
    p.on('pageerror',lambda err:errors.append(str(err)))
    p.goto(url); p.locator('#beats button').first.wait_for(); p.evaluate('document.fonts.ready')
    p.screenshot(path=str(OUT/'desktop.png'),full_page=True)
    p.locator('#disc').focus()
    p.keyboard.down('ArrowRight')
    levels.append(['free-default-closed', level(p, 270)])
    p.keyboard.down('g')
    levels.append(['free-held-open', level(p, 285)])
    p.keyboard.up('g')
    p.wait_for_timeout(170)
    levels.append(['free-released-closed', level(p, 200)])
    p.keyboard.up('ArrowRight')
    p.keyboard.down('ArrowLeft'); p.keyboard.down('g')
    assert level(p, 200) > .01
    p.evaluate("window.dispatchEvent(new Event('blur'))")
    p.wait_for_timeout(190)
    stopped = p.locator('#readout').inner_text()
    levels.append(['free-window-blur', level(p, 220)])
    assert stopped == p.locator('#readout').inner_text()
    assert p.locator('#gate').get_attribute('aria-pressed') == 'false'
    p.keyboard.up('g'); p.keyboard.up('ArrowLeft')
    assert all(dict(levels)[k] == 0 for k in ['free-default-closed','free-released-closed','free-window-blur']), levels
    assert dict(levels)['free-held-open'] > .02, levels
    p.locator('#play').click(); p.wait_for_function("document.querySelector('#play').textContent.includes('停止')")
    levels.append(['phrase',level(p)]); assert levels[-1][1]>.02,levels
    p.locator('#loop').click(); p.wait_for_timeout(5300)
    assert p.locator('#play').inner_text()=='■ 停止试听'
    p.locator('#play').click(); p.locator('#loop').click()
    p.locator('#recDisc').click(); p.wait_for_function("document.querySelector('#recDisc').textContent.includes('完成')")
    box=p.locator('#disc').bounding_box(); cx=box['x']+box['width']/2; cy=box['y']+box['height']/2; radius=box['width']*.37
    p.mouse.move(cx+radius,cy); p.mouse.down(); live=[]
    for i in range(1,37):
        a=(i if i<18 else 36-i)/18*2.8
        p.mouse.move(cx+radius*math.cos(a),cy+radius*math.sin(a)); p.wait_for_timeout(18)
        live.append(p.evaluate('readPeak()'))
    p.mouse.up(); p.locator('#disc').focus(); p.keyboard.down('ArrowRight'); p.wait_for_timeout(260); p.keyboard.up('ArrowRight')
    levels.append(['record-disc', max(live)]); assert levels[-1][1]>.02,levels
    p.locator('#recDisc').click(); recorded=saved(p)
    assert len(recorded['disc'])>=15 and recorded['disc'][-1][0]==8
    p.locator('#recGate').click(); p.wait_for_function("document.querySelector('#recGate').textContent.includes('完成')")
    p.keyboard.down('g'); levels.append(['record-gate',level(p,240)]); p.keyboard.up('g'); p.wait_for_timeout(170)
    p.keyboard.down('g'); p.wait_for_timeout(220); p.keyboard.up('g')
    p.locator('#recGate').click(); gated=saved(p)
    assert gated['disc']==recorded['disc'] and len(gated['gate'])==5
    assert levels[-1][1]>.01,levels
    p.locator('#recGate').click(); p.wait_for_function("document.querySelector('#recGate').textContent.includes('完成')")
    p.locator('#undo').click(); assert saved(p)==gated
    p.locator('#compare').click(); p.wait_for_function("document.querySelector('#status').textContent.includes('正在试听修改前')")
    p.locator('#play').click()
    p.locator('#beats button').nth(3).click(); p.locator('#editGate').click(); flipped=saved(p)
    assert flipped['gate']!=gated['gate'] and flipped['disc']==gated['disc']
    p.locator('#undo').click(); assert saved(p)==gated
    p.locator('#mid').focus(); p.keyboard.press('End'); edited=saved(p); assert [3.5,1] in edited['disc']
    p.locator('#audition').click(); p.wait_for_function("document.querySelector('#status').textContent.includes('试听结束')")
    download(p,'json',OUT/'browser-score.json'); download(p,'wav',OUT/'browser.wav')
    assert json.loads((OUT/'browser-score.json').read_text())==edited
    p.locator('#file').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':b'{"bad":true}'})
    p.wait_for_function("document.querySelector('#status').textContent.includes('打开失败')")
    assert saved(p)==edited
    p.reload(); p.wait_for_function("document.querySelector('#status').textContent.includes('已恢复')")
    assert saved(p)==edited
    p.locator('#file').set_input_files(str(ROOT/'demo/tide-dialogue.json')); p.wait_for_function("document.querySelector('#status').textContent.includes('已打开')")
    p.locator('#beats button').nth(3).click(); p.locator('#editGate').click()
    p.screenshot(path=str(OUT/'edited.png'),full_page=True)
    p.locator('#file').set_input_files(str(ROOT/'demo/tide-dialogue.json'))
    p.wait_for_function("document.querySelector('#status').textContent.includes('已打开')")
    p.locator('#beats button').nth(7).click(); p.locator('#editGate').click()
    p.locator('#compare').click()
    assert p.locator('#versionDiff').get_attribute('open') is not None
    assert p.locator('#diffTitle').inner_text().endswith('8')
    assert '73%–100% 关→开' in p.locator('#diffTimes').inner_text()
    p.locator('#play').click(); p.locator('#undo').click()
    original = saved(p)
    p.locator('#beats button').nth(3).click()
    p.locator('#cutLength').select_option('2'); p.locator('#cutTrack').select_option('disc')
    p.locator('#cutListen').click()
    p.wait_for_function("document.querySelector('#status').textContent.includes('正在预听剪辑')")
    assert saved(p) == original
    assert level(p,220) > .02
    p.locator('#cutApply').click()
    assert saved(p)['disc'] != original['disc'] and saved(p)['gate'] == original['gate']
    p.locator('#undo').click(); assert saved(p) == original
    p.locator('#cutTrack').select_option('both'); p.locator('#cutApply').click()
    download(p,'json',OUT/'reverse-duet.json'); download(p,'wav',OUT/'reverse-duet.wav')
    intervals = p.locator('#diffTimes').inner_text()
    assert intervals == ('第 4 拍：12%–20% 关→开；26%–38% 开→关；'
                         '约 64% 处，不足 0.01% 拍长，开→关；79%–100% 关→开。'), intervals
    p.screenshot(path=str(OUT/'cut-desktop.png'),full_page=True)
    mobile=browser.new_context(viewport={'width':390,'height':844},locale='zh-CN',has_touch=True,is_mobile=True,device_scale_factor=1,reduced_motion='reduce')
    m=mobile.new_page(); m.on('pageerror',lambda err:errors.append(str(err))); m.goto(url); m.locator('#beats button').first.wait_for(); m.evaluate('document.fonts.ready')
    m.locator('#recDisc').tap(); m.wait_for_function("document.querySelector('#recDisc').textContent.includes('完成')")
    m.locator('#disc').scroll_into_view_if_needed(); mb=m.locator('#disc').bounding_box(); tx=mb['x']+mb['width']/2; ty=mb['y']+mb['height']/2
    cdp=mobile.new_cdp_session(m)
    def touch(kind,pts): cdp.send('Input.dispatchTouchEvent',{'type':kind,'touchPoints':pts})
    touch('touchStart',[{'x':tx+70,'y':ty}])
    for i in range(1,13):
        ang=i*.17;touch('touchMove',[{'x':tx+70*math.cos(ang),'y':ty+70*math.sin(ang)}]);m.wait_for_timeout(20)
    touch('touchEnd',[]); m.locator('#finishTake').scroll_into_view_if_needed(); m.wait_for_timeout(150); m.locator('#finishTake').tap()
    m.wait_for_function("localStorage.getItem('cue-cut-duet.v1')", timeout=2500)
    assert len(saved(m)['disc'])>8
    m.locator('#recGate').tap(); m.wait_for_function("document.querySelector('#recGate').textContent.includes('完成')")
    m.locator('#gate').scroll_into_view_if_needed(); gb=m.locator('#gate').bounding_box()
    touch('touchStart',[{'x':gb['x']+25,'y':gb['y']+20}]);m.wait_for_timeout(350);touch('touchEnd',[])
    m.locator('#finishTake').scroll_into_view_if_needed(); m.wait_for_timeout(150); m.locator('#finishTake').tap(); m.wait_for_function("JSON.parse(localStorage.getItem('cue-cut-duet.v1')).gate.length===3"); assert len(saved(m)['gate'])==3
    m.locator('#file').set_input_files(str(ROOT/'demo/tide-dialogue.json')); m.wait_for_function("document.querySelector('#status').textContent.includes('已打开')")
    m.evaluate('window.scrollTo(0,0)');m.wait_for_timeout(500);m.screenshot(path=str(OUT/'mobile.png'),full_page=True)
    assert m.evaluate('document.documentElement.scrollWidth<=innerWidth')
    m.locator('#beats button').nth(4).tap(); m.locator('#cutLength').select_option('2')
    m.locator('#cutTrack').select_option('gate'); m.locator('#cutMode').select_option('copy')
    m.locator('#cutSource').select_option('1'); m.locator('#cutApply').tap()
    assert saved(m)['disc']==original['disc'] and saved(m)['gate']!=original['gate']
    m.locator('#versionDiff summary').tap()
    m.screenshot(path=str(OUT/'cut-mobile.png'),full_page=True)
    m.locator('#undo').tap(); assert saved(m)==original
    for w in (320,650,700,900):
        p.set_viewport_size({'width':w,'height':850})
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth'),w
    browser_version=browser.version; browser.close()
assert not errors,errors
server.shutdown()
metrics={'browser':browser_version,'desktop':[1280,900],'touch':[390,844],'monitorPeak':dict(levels),'discPoints':len(recorded['disc']),'gatePoints':gated['gate'],'desktopKeyboard':True,'touchDiscAndGate':True,'loopPastFiveSeconds':True,'invalidImportKeepsScore':True,'reloadRestoresScore':True,'cancelRestoresTake':True,'reducedMotionTested':True,'cutPreviewNonDestructive':True,'reverseThenUndo':True,'touchGateCopy':True,'eighthBeatDiffIntervals':True,'pageErrors':errors}
(OUT/'browser.json').write_text(json.dumps(metrics,indent=2,ensure_ascii=False)+'\n')
print(json.dumps(metrics,ensure_ascii=False))
