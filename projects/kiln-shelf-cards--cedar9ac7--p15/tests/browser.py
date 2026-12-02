"""Run the real six-shelf campaign. Set KILN_EVIDENCE to save screenshots and JSON elsewhere."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import json, os, shutil
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[1]
out=Path(os.environ.get("KILN_EVIDENCE",root/"evidence"))
prefix=os.environ.get("KILN_STAGE","v3")
out.mkdir(parents=True,exist_ok=True)
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=str(root)))
Thread(target=server.serve_forever,daemon=True).start()
url=f"http://127.0.0.1:{server.server_port}/"
errors=[]
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ.get("CHROMIUM") or shutil.which("chromium"),args=["--no-sandbox"])
    desktop=browser.new_context(viewport={"width":1280,"height":900},reduced_motion="reduce")
    p=desktop.new_page()
    p.on("pageerror",lambda ex:errors.append(str(ex)))
    p.goto(url);p.locator(".tile").first.wait_for()
    assert p.locator('html').get_attribute('lang')=='zh-CN'
    p.screenshot(path=out/(prefix+"-desktop.png"),full_page=True)
    p.locator('#language').click();assert p.locator('h1').inner_text()=='Ochre Garden' 
    mobile=browser.new_context(viewport={"width":390,"height":844},device_scale_factor=1,is_mobile=True,has_touch=True,reduced_motion="reduce")
    m=mobile.new_page();m.goto(url);m.locator(".tile").first.wait_for()
    m.screenshot(path=out/(prefix+"-mobile.png"),full_page=True)
    assert m.evaluate("document.documentElement.scrollWidth===innerWidth")
    m.locator('[data-trace="1"]').tap()
    assert m.locator('.edge.traced').count()==3 and m.locator('.trace-read .reading').count()==3
    assert 'A2–B2' in m.locator('.trace-read').inner_text() and 'B2–C2' in m.locator('.trace-read').inner_text()
    m.screenshot(path=out/(prefix+"-trace.png"),full_page=True)
    m.locator('[data-locate]').tap()
    assert m.locator('#selected').inner_text().startswith('A2') and m.locator('#moves').inner_text()=='0'
    m.locator('[data-trace="1"]').tap();assert not m.locator('.trace-read').count()
    m.locator('#guide').tap();assert '提示和撤销都免费' in m.locator('#modalbody').inner_text()
    m.locator('#close').tap()
    m.locator('#hint').tap();assert '最短解' in m.locator('#feedback').inner_text()
    m.locator('[data-cell="8"]').tap();m.locator('#flip').tap(); assert m.locator('#moves').inner_text()=='1'
    assert m.locator('#selected').inner_text().startswith('C3')
    m.locator('#collection').tap();m.locator('[data-shelf="1"]').tap()
    m.locator('#collection').tap();m.locator('[data-shelf="0"]').tap()
    m.reload();assert m.locator('#moves').inner_text()=='1'
    assert m.locator('#selected').inner_text()=='C3 · 背面'
    m.evaluate("""localStorage.setItem('kilnshelf-cedar-p15-v1',JSON.stringify({version:1,shelf:0,selected:8,history:[[8,'flip']],best:[null,null,null,null,null,null]}))""")
    m.reload();assert m.locator('#moves').inner_text()=='1' and m.locator('#selected').inner_text()=='C3 · 背面' 
    m.locator('#undo').tap();assert m.locator('#moves').inner_text()=='0'
    p.locator('[data-cell="0"]').focus()
    for key,cell in [('ArrowLeft','0'),('ArrowDown','3'),('End','5'),('Control+Home','0')]:
        p.keyboard.press(key);assert p.evaluate("document.activeElement.dataset.cell")==cell
    for op in ['r','f','z','z']:p.keyboard.press(op)
    assert p.locator('#moves').inner_text()=='0'
    p.locator('#guide').click();assert p.locator('dialog').is_visible();p.keyboard.press('Escape')
    assert p.evaluate("document.activeElement.id")=='guide'
    records=[]
    for j in range(6):
        par=int(p.locator('#par').inner_text()); title=p.locator('h1').inner_text()
        for left in range(par,0,-1):
            p.locator('#hint').click()
            note=p.locator('#feedback').inner_text()
            assert f'from here: {left} move' in note
            p.locator('#turn' if 'Turn clockwise' in note else '#flip').click()
        assert p.locator('dialog').is_visible() and p.locator('.stars .on').count()==3
        assert p.locator('#matched').inner_text()=='6/6'
        records.append({'title':title,'minimum':par,'moves':int(p.locator('#moves').inner_text()),'stars':3})
        if j==0:p.screenshot(path=out/(prefix+"-solved.png"))
        p.locator('[data-next]').click()
    assert p.locator('.shelfchoice small').all_inner_texts()==[f"3★ · {r['minimum']} moves" for r in records]
    p.reload();p.locator('#collection').click();assert p.locator('.shelfchoice small').first.inner_text()=='3★ · 3 moves'
    p.locator('[data-shelf="0"]').click();assert p.locator('#moves').inner_text()=='3'
    p.locator('#reset').click();assert p.locator('#moves').inner_text()=='0'
    p.locator('#turn').click();p.locator('#reset').click();assert p.locator('#moves').inner_text()=='0'
    p.evaluate("localStorage.setItem('kilnshelf-cedar-p15-v1','{{')");p.reload()
    assert 'fresh shelf' in p.locator('#feedback').inner_text()
    for excess,expected in [(4,1),(2,2)]:
        for _ in range(excess):p.locator('#flip').click()
        for _ in range(3):
            p.locator('#hint').click()
            p.locator('#turn' if 'Turn clockwise' in p.locator('#feedback').inner_text() else '#flip').click()
        assert p.locator('.stars .on').count()==expected
        p.locator('[data-replay]').click()
    assert not errors, errors
    summary={'browser':browser.version,'campaign':records,'keyNavigation':True,'mobileTapUndoReload':True,'resumeEachShelf':True,'migratedV1':True,'oneAndTwoStarBoundaries':True,'chineseHelp':True,'mobileTraceSeamsLocation':True,'corruptSaveRecovers':True,'pageErrors':errors}
    (out/(prefix+'-browser.json')).write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary))
    browser.close()
server.shutdown()
