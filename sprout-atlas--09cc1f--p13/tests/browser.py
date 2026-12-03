"""Run from the project root with Python Playwright and Chromium installed."""
import functools
import os
from pathlib import Path
import shutil
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / 'evidence'
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

def pos(page, p):
    return page.locator('#board').evaluate(
        '(s,p)=>{const a=new DOMPoint(...p).matrixTransform(s.getScreenCTM());return [a.x,a.y]}', p)

def seed(page, letter):
    text = page.locator('[data-seed="'+letter+'"] circle').first
    return [float(text.get_attribute(axis)) for axis in ['cx', 'cy']]

def hand(page, path, preview=None):
    page.mouse.move(*pos(page,path[0]))
    page.mouse.down()
    for i,p in enumerate(path[1:]):
        page.mouse.move(*pos(page,p),steps=3)
        if preview and i==len(path)//2:
            page.screenshot(path=EVIDENCE/preview)
    page.mouse.up()

def click_path(page, path):
    page.locator('#tap').click()
    for p in path:
        page.mouse.click(*pos(page,p))

def shot(page, file):
    page.screenshot(path=EVIDENCE/file, full_page=True)

def main():
    handler=functools.partial(Quiet,directory=str(ROOT))
    server=ThreadingHTTPServer(('127.0.0.1',0),handler)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    url=f'http://127.0.0.1:{server.server_port}/'
    observations=[]
    with sync_playwright() as api:
        browser=api.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium'), args=['--no-sandbox','--disable-dev-shm-usage'])
        desktop=browser.new_context(viewport={'width':1365,'height':880}, device_scale_factor=1)
        page=desktop.new_page()
        errors=[]
        page.on('pageerror',lambda exc:errors.append(str(exc)))
        page.goto(url)
        page.locator('[data-seed="E"]').wait_for()
        shot(page,'desktop.png')
        assert page.locator('#count-faces').inner_text()=='3'
        c,d,e=[seed(page,n) for n in 'CDE']
        hand(page,[c,d])
        assert '旧线' in page.locator('#status').inner_text()
        assert page.locator('#count-moves').inner_text()=='3'
        shot(page,'rejected.png')
        expect(page.locator('[data-conflict]')).to_be_visible()
        expect(page.locator('[data-invalid]')).to_be_visible()
        page.locator('#rewind').click()
        expect(page.locator('[data-conflict]')).to_have_count(0)
        page.locator('#cancel').click();page.locator('#draw').click()
        hand(page,[c,[137,64],[102,91],[94,152],[110,214],[169,260],[241,284],d],'drawing.png')
        assert page.locator('#midpoint').is_visible(),page.locator('#status').inner_text()
        # Select the seed manually at a bent corner, not the default midpoint.
        page.mouse.click(*pos(page,[110,214]))
        assert page.locator('#count-moves').inner_text()=='4'
        f=seed(page,'F')
        assert abs(f[0]-110)<2
        click_path(page,[f,[67,229],[58,284],[117,314],[367,326],[561,278],[599,194],[584,122],e])
        assert page.locator('#midpoint').is_visible(),page.locator('#status').inner_text()
        page.locator('#midpoint').click()
        assert page.locator('#turn-title').inner_text()=='青墨获胜'
        assert page.locator('#count-lives').inner_text()=='1'
        shot(page,'finished.png')
        page.locator('#back').click()
        assert page.locator('#count-moves').inner_text()=='4'
        page.locator('#back').click()
        page.locator('#board').focus();page.keyboard.press('ArrowRight')
        expect(page.locator('#count-moves')).to_have_text('4')
        page.locator('#return').click()
        page.reload()
        assert page.locator('#turn-title').inner_text()=='青墨获胜'
        page.locator('#restart').click();page.locator('#reset-ok').click()
        assert page.locator('#count-moves').inner_text()=='3'
        # A route with a genuinely reusable prefix. The final detour crosses
        # the bank. Rewind one segment and finish from the retained waypoint.
        prefix=[c,[137,64],[102,91],[94,152],[110,214],[169,260],[241,284]]
        click_path(page,[*prefix,[381,125],d])
        expect(page.locator('[data-conflict]')).to_be_visible()
        shot(page,'reroute-conflict.png');page.locator('#rewind').click()
        tip=page.locator('[data-pen-tip]')
        assert abs(float(tip.get_attribute('cx'))-241)<2
        page.mouse.click(*pos(page,[256,308]));page.locator('#undo').click()
        assert abs(float(tip.get_attribute('cx'))-241)<2
        shot(page,'reroute-retained.png')
        page.mouse.click(*pos(page,d));page.locator('#midpoint').click()
        expect(page.locator('#count-moves')).to_have_text('4')
        observations.append('Rejected path retained: marked earliest collision, preserved six entered waypoints, removed one trial detour, then planted and committed the revised fourth move.')
        page.locator('#open-library').click();page.locator('[data-preset="leaf"]').click()
        a,b=[seed(page,n) for n in 'AB']
        click_path(page,[a,b]);page.locator('#midpoint').click()
        assert page.locator('#turn-title').inner_text()=='赤墨获胜'
        page.locator('#open-rules').click()
        assert page.get_by_text('棋桌指南').is_visible()
        page.keyboard.press('Escape')
        assert not page.locator('dialog').is_visible()
        page.locator('#restart').click();page.locator('#reset-ok').click()
        page.locator('#board').focus()
        page.keyboard.press('Enter')
        for direction,count in [('ArrowLeft',2),('ArrowUp',12)]:
            for _ in range(count):page.keyboard.press(direction)
        page.keyboard.press('Enter')
        page.locator('#midpoint').focus();page.keyboard.press('Enter')
        expect(page.locator('#turn-title')).to_have_text('赤墨获胜')
        observations.append('Desktop 1365×880: Bay puzzle 3→5; illegal crossing refused; freehand seed manually placed; tap-polyline finish; review, reload, retry; Leaf puzzle 1→2; rules keyboard-close; keyboard-only drawing and planting.')
        # The enclosed isolated seed remains playable. Finish with two spare
        # tips trapped in distinct faces on opposite sides of the outer ring.
        page.locator('#open-library').click();page.locator('[data-preset="nest"]').click()
        a,b,c=[seed(page,n) for n in 'ABC']
        click_path(page,[b,[319,147],[340,130],[355,147],[350,165],b]);page.locator('#midpoint').click()
        d=seed(page,'D')
        click_path(page,[a,[147,260],[240,315],[536,290],[551,133],c]);page.locator('#midpoint').click()
        click_path(page,[b,d]);page.locator('#midpoint').click()
        expect(page.locator('#turn-title')).to_have_text('赤墨获胜')
        expect(page.locator('#count-lives')).to_have_text('2')
        observations.append('Nest puzzle 1→4, ended with two non-cofacial lives.')
        for count in range(1,5):
            page.locator('#new-board').click();page.locator('[data-size="'+str(count)+'"]').click();page.locator('#start').click()
            for i in range(count):
                a=seed(page,chr(65+i));x,y=a
                click_path(page,[a,[x-44,y-30],[x-50,y-68],[x-8,y-79],[x+27,y-52],[x+31,y-25],a])
                page.locator('#midpoint').click()
                midpoint=seed(page,chr(65+count+2*i))
                click_path(page,[a,midpoint]);page.locator('#midpoint').click()
            expect(page.locator('#turn-title')).to_have_text('赤墨获胜')
            expect(page.locator('#count-moves')).to_have_text(str(2*count))
        observations.append('All 1–4 seed local match configurations played from start to terminal (2, 4, 6 and 8 moves).')
        mobile=browser.new_context(viewport={'width':390,'height':844},device_scale_factor=1,has_touch=True,is_mobile=True)
        phone=mobile.new_page();phone.on('pageerror',lambda exc:errors.append(str(exc)));phone.goto(url)
        phone.locator('[data-seed="E"]').wait_for()
        shot(phone,'narrow.png')
        assert phone.evaluate('document.documentElement.scrollWidth<=innerWidth')
        phone.locator('#tap').tap()
        c,d=seed(phone,'C'),seed(phone,'D')
        for pt in [c,[137,64],[102,91],[94,152],[110,214],[169,260],[241,284],[381,125],d]:
            phone.touchscreen.tap(*pos(phone,pt))
        expect(phone.locator('[data-conflict]')).to_be_visible()
        shot(phone,'narrow-conflict.png')
        phone.locator('#rewind').tap()
        expect(phone.locator('[data-pen-tip]')).to_be_visible()
        phone.touchscreen.tap(*pos(phone,d));phone.locator('#midpoint').tap()
        expect(phone.locator('#count-moves')).to_have_text('4')
        phone.locator('#new-board').tap();phone.locator('[data-size="1"]').tap();phone.locator('#start').tap()
        phone.locator('#draw').tap()
        a=seed(phone,'A')
        touch=mobile.new_cdp_session(phone)
        def finger(kind,p=None):
            points=[] if p is None else [dict(zip(('x','y'),pos(phone,p)))]
            touch.send('Input.dispatchTouchEvent',{'type':kind,'touchPoints':points})
        finger('touchStart',a)
        for p in [[354,129],[348,98],[319,86],[290,95],[273,128],[275,157],[300,177],a]:finger('touchMove',p)
        finger('touchEnd')
        assert phone.locator('#midpoint').is_visible(),phone.locator('#status').inner_text()
        phone.locator('#midpoint').tap()
        expect(phone.locator('#count-moves')).to_have_text('1')
        phone.locator('#tap').tap()
        for n in 'AB':
            x,y=pos(phone,seed(phone,n));phone.touchscreen.tap(x,y)
        phone.locator('#midpoint').tap()
        expect(phone.locator('#turn-title')).to_have_text('赤墨获胜')
        assert phone.locator('#count-moves').inner_text()=='2'
        shot(phone,'narrow-finish.png')
        observations.append('Mobile 390×844: native touch events drew a self-loop, then tap A→B, completed a fresh two-player one-seed match in two moves. Zero horizontal overflow.')
        phone.locator('#new-board').tap();phone.locator('[data-size="2"]').tap();phone.locator('#start').tap()
        a,b=[seed(phone,n) for n in 'AB']
        # Reproduce the independent reviewer's +10,-5 CSS-pixel touch.
        screen_a=pos(phone,a);phone.touchscreen.tap(*screen_a)
        phone.touchscreen.tap(round(screen_a[0]+10),round(screen_a[1]-5))
        expect(phone.locator('[data-pen-tip]')).to_be_visible()
        expect(phone.locator('#undo')).to_be_visible()
        assert '自连' not in phone.locator('#status').inner_text()
        shot(phone,'narrow-corner.png')
        phone.locator('#undo').tap();phone.locator('#cancel').tap()
        for path in [[a,b],[a,[257,162],[393,171],b]]:
            for pt in path:phone.touchscreen.tap(*pos(phone,pt))
            expect(phone.locator('#midpoint')).to_be_visible()
            phone.locator('#midpoint').tap()
        expect(phone.locator('#count-moves')).to_have_text('2')
        expect(phone.locator('#count-faces')).to_have_text('2')
        shot(phone,'narrow-channel.png')
        observations.append('Mobile tap mode: two A→B routes formed a thin face, with roughly 6–8 CSS pixels between their interiors.')
        c,d=seed(phone,'C'),seed(phone,'D')
        between=[(u+v)/2 for u,v in zip(c,d)]
        phone.touchscreen.tap(*pos(phone,between))
        expect(phone.locator('#choices button')).to_have_count(2)
        shot(phone,'narrow-choose.png')
        phone.locator('#choices button').filter(has_text='C ·').tap()
        phone.touchscreen.tap(*pos(phone,between))
        phone.locator('#choices button').filter(has_text='D ·').tap()
        phone.locator('#midpoint').tap()
        expect(phone.locator('#count-moves')).to_have_text('3')
        observations.append('Reviewer displacement +10,-5 CSS px kept its waypoint. Two adjacent endpoints were selected by letter for a legal third move through the thin face.')
        assert not errors, errors
        observations.append('Page errors: 0.')
        browser.close()
    server.shutdown()
    print('\n'.join(observations))

if __name__=='__main__':
    main()
