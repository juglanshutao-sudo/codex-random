"""Compare every proof's actual geometry with the exported street panel."""
import functools, json, sys
from pathlib import Path
from http.server import ThreadingHTTPServer
from threading import Thread
from playwright.sync_api import sync_playwright
from flow import ROOT, QuietHandler

out=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'evidence/v2';out.mkdir(exist_ok=True,parents=True)
server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(QuietHandler,directory=ROOT));Thread(target=server.serve_forever,daemon=True).start()
report={}
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    for mode,width,height in [('desktop',1366,920),('mobile',390,844)]:
        ctx=browser.new_context(viewport={'width':width,'height':height},has_touch=mode=='mobile',is_mobile=mode=='mobile');p=ctx.new_page();p.goto(f'http://127.0.0.1:{server.server_port}');p.locator('#art [tabindex="0"]').focus();p.keyboard.press('ArrowRight');p.keyboard.press('Enter');assert p.locator('dialog').is_visible();p.locator('#close').click();room=p.locator('#window-marker').get_attribute('data-selected');address=p.locator('#currentroom').inner_text()
        for i in [0,1,2,3]:
            p.locator(f'[data-time="{i}"]').click();assert p.locator('#window-marker').get_attribute('data-selected')==room and p.locator('#currentroom').inner_text()==address
        p.reload();assert p.locator('#window-marker').get_attribute('data-selected')==room;assert p.locator('#art [tabindex="0"]').count()==1
        p.locator('#export').click();frames=p.locator('.frame-list input');frames.nth(2).uncheck();frames.nth(3).uncheck();ratios=[]
        for i in range(4):
            if i:frames.nth(i).check()
            dims=p.locator('#preview>svg>svg').evaluate_all('(els)=>els.map(e=>{const b=e.querySelector("[data-paper]").getBoundingClientRect();const m=e.getScreenCTM();return [b.width,b.height,m.a,m.d]})');assert len(dims)==i+1
            for w,h,sx,sy in dims:assert abs(w/h-1240/440)<.001 and abs(sx-sy)<.0001, dims
            ratios.append(round(dims[0][0]/dims[0][1],5))
        p.screenshot(path=out/f'{mode}-proof.png');p.locator('#close').click();p.screenshot(path=out/f'{mode}-selected.png');report[mode]={'address':address,'room':room,'frame_ratios_at_1_to_4_panels':ratios,'source_ratio':1240/440,'one_keyboard_entry':True,'marker_after_four_times_and_reload':True};ctx.close()
    browser.close()
server.shutdown();print(json.dumps(report,ensure_ascii=False,indent=2))
