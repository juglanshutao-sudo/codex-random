"""Real Chromium input, download XML, local storage, mobile touch and screenshots."""
import os
from pathlib import Path
import xml.etree.ElementTree as ET
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
base = os.getenv("STUDIO_URL","http://127.0.0.1:7112")
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.getenv('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox','--disable-dev-shm-usage'])
    for mobile in [False,True]:
        name = 'mobile' if mobile else 'desktop'
        w,h = (390,844) if mobile else (1320,850)
        ctx=browser.new_context(viewport={'width':w,'height':h},has_touch=mobile,is_mobile=mobile,accept_downloads=True)
        page=ctx.new_page()
        errors=[]
        page.on('pageerror',lambda e: errors.append(str(e)))
        if not os.getenv("STUDIO_URL"):
            def local(route):
                from urllib.parse import urlparse
                path=urlparse(route.request.url).path.lstrip('/') or 'index.html'
                if path not in {'index.html','app.mjs','geometry.mjs','seams.mjs','style.css','favicon.ico'} or not (root/path).is_file():
                    route.fulfill(status=404,body='');return
                mime='text/javascript' if path.endswith('.mjs') else ('text/css' if path.endswith('.css') else 'text/html')
                route.fulfill(body=(root/path).read_bytes(),content_type=mime+'; charset=utf-8')
            ctx.route(base+'/**',local)
        page.goto(base)
        page.wait_for_selector('[data-node="0"]')
        def act(sel):
            el=page.locator(sel)
            el.tap() if mobile else el.click()
        def value(sel):
            return page.locator(sel).inner_text()
        def xy(x,y):
            box=page.locator('#canvas').bounding_box()
            return (box['x']+box['width']*x/840,box['y']+box['height']*y/480)
        cdp=ctx.new_cdp_session(page)
        def gesture(points):
            if mobile:
                for i,(x,y) in enumerate(points):
                    cdp.send('Input.dispatchTouchEvent',{'type':'touchStart' if i==0 else 'touchMove','touchPoints':[{'x':x,'y':y}]})
                cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]})
            else:
                page.mouse.move(*points[0]);page.mouse.down()
                for pos in points[1:]:
                    page.mouse.move(*pos,steps=4)
                page.mouse.up()
        assert value('#total')=='274'
        gesture([xy(368,136),xy(367,131),xy(365,128)])
        state=page.evaluate("JSON.parse(localStorage.getItem('andamento-studio-v1'))")
        assert state['points'][3] != [368,136]
        act('#align')
        assert value('#total')=='270'
        act('[data-tool="stone"]')
        # Use an interior point of a stone, including touch on mobile.
        pos=page.locator('#tiles polygon').nth(74).evaluate("""el=>{const a=el.getBBox(),p=new DOMPoint(a.x+a.width/2,a.y+a.height/2).matrixTransform(el.getScreenCTM());return [p.x,p.y]}""")
        (page.touchscreen.tap if mobile else page.mouse.click)(*pos)
        assert page.locator('#split').is_enabled()
        act('[data-color="4"]');act('#split')
        assert value('#total')=='271'
        page.screenshot(path=root/'evidence'/f'{name}.png',full_page=True)
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        with page.expect_download() as file:
            act('#export')
        out=file.value.path()
        svg=ET.parse(out).getroot()
        polys=svg.findall('.//{http://www.w3.org/2000/svg}polygon')
        ui=page.locator('#tiles polygon').evaluate_all("nodes=>nodes.map(n=>[n.dataset.stone,n.getAttribute('points'),n.getAttribute('fill')])")
        assert [[q.get('data-stone'),q.get('points'),q.get('fill')] for q in polys]==ui
        if not mobile:file.value.save_as(root/'examples'/'edited-river.svg')
        page.reload();page.wait_for_selector('[data-node="0"]')
        assert value('#total')=='271' and value('#saved')=='已恢复本机草稿'
        recovered=page.evaluate("JSON.parse(localStorage.getItem('andamento-studio-v1'))")
        assert len(recovered['cuts'])==1 and recovered['paint'][0]['color']==4
        if not mobile:
            import json
            (root/'examples'/'edited-river.json').write_text(json.dumps(recovered,ensure_ascii=False,indent=2)+'\n')
        assert abs(float(value('#clearance'))-0.174)<0.001
        act('#locate')
        assert '最窄缝' in value('#detailTitle')
        act('#repair')
        assert float(value('#clearance'))>=2.1 and '均达到目标' in value('#seamInfo')
        act('#locate')
        page.screenshot(path=root/'evidence'/f'{name}-repair.png',full_page=True)
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        with page.expect_download() as repaired_file:
            act('#export')
        repaired=repaired_file.value.path()
        real_count=len(ET.parse(repaired).getroot().findall('.//{http://www.w3.org/2000/svg}polygon'))
        assert real_count==int(value('#total'))
        if not mobile:repaired_file.value.save_as(root/'examples'/'repaired-river.svg')
        page.reload();page.wait_for_selector('[data-node="0"]')
        assert float(value('#clearance'))>=2.1 and '取消修边'==value('#repair')
        act('#repair');assert float(value('#clearance'))<1
        act('#undo');assert float(value('#clearance'))>=2.1
        act('[data-tool="draw"]')
        gesture([xy(x,y) for x,y in [(90,260),(170,223),(235,188),(365,165),(510,200),(645,256),(735,250)]])
        assert '重新铺石' in value('#status')
        act('#undo')
        assert value('#total')=='271'
        page.locator('#preset').select_option('2')
        assert '内弯翻折' in value('#warning')
        page.locator('#canvas').focus()
        page.keyboard.press(']');page.keyboard.press('ArrowRight')
        assert not errors,errors
        print(f'{name} {w}x{h}: drag, aligned layout, select, recolor, split, native SVG download and exact XML match {len(polys)} pieces; reload, redraw, undo, keyboard, fold warning, measured seam 0.174 to 2.100, repair restore/undo, lens, native repaired SVG download and horizontal fit passed')
        ctx.close()
    browser.close()
