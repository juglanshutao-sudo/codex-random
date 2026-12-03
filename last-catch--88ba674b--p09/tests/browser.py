"""Run UI inputs against an ephemeral loopback server in a fresh Chromium context."""
import functools
import threading
import http.server
import argparse
import json
import shutil
import subprocess
import tempfile
from pathlib import Path
from playwright.sync_api import expect, sync_playwright

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'evidence'
KEY='the-last-catch.v1'
def run(make_movie=False):
    OUT.mkdir(exist_ok=True)
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self,*args): pass
    server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=ROOT))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    url=f'http://127.0.0.1:{server.server_port}/index.html'
    logs=[]; errors=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
        def context(touch=False,rate=0):
            c=browser.new_context(viewport={'width':390 if touch else 1280,'height':844 if touch else 900},
                has_touch=touch,is_mobile=touch,reduced_motion='reduce',device_scale_factor=1)
            page=c.new_page()
            if rate:
                # The application receives controlled presentation timestamps.
                # Playwright's own actionability checks still use native frames.
                page.add_init_script("""(() => {
                  let simFrame, t=0;
                  const native=window.requestAnimationFrame.bind(window);
                  window.requestAnimationFrame=cb=>cb.name==='frame' ? (simFrame=cb,1) : native(cb);
                  window.testFrame=()=>simFrame(t+=1000/RATE);
                })()""".replace('RATE',str(rate)))
            page.on('pageerror',lambda e:errors.append(str(e)));page.goto(url);page.locator('#mainAction').wait_for()
            return page
        def state(p):return p.evaluate('(k)=>JSON.parse(localStorage.getItem(k))',KEY)
        def shot(p,n):
            p.screenshot(path=OUT/(n+'.png'),full_page=True)
            assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
        def press(p,sel,mobile=False):
            b=p.locator('#'+sel)
            if mobile:b.tap()
            else:b.click()
        def advance(p,n,mobile=False):
            for _ in range(n):
                if mobile:press(p,'forward',True)
                else:p.keyboard.press('ArrowRight')
        def choose(p,label):
            p.locator('#timing').click();p.get_by_role('button',name=label,exact=True).click()
        def full(p,i,arms,drops,mobile=False,restore=False):
            press(p,'mainAction',mobile)
            last=0
            for beat in arms:
                advance(p,beat-last,mobile);press(p,'mainAction',mobile);last=beat
            press(p,'seal',mobile);press(p,'mainAction',mobile)
            last=0
            for beat in drops:
                advance(p,beat-last,mobile)
                if restore and last==0:
                    old=state(p);p.reload();assert p.locator('#instruction').is_visible()
                    assert p.locator('#mainAction').inner_text().startswith('继续')
                    press(p,'mainAction',mobile);assert state(p)['tick']==old['tick']
                if mobile:press(p,'mainAction',True)
                else:p.keyboard.press('Space')
                last=beat
            while state(p)['phase']=='fly':advance(p,1,mobile)
            x=state(p);logs.append({'device':'touch' if mobile else 'keyboard','act':i,'phase':x['phase'],'falls':x['falls'],'run':x['history'][-1]})
            return x
        p=context();shot(p,'desktop')
        p.locator('#help').click();assert p.locator('#dialog').is_visible();p.keyboard.press('Escape')
        for i,(arms,drops) in enumerate([([4],[3]),([5],[4]),([4,11],[3,11]),([3],[2,10])],1):
            x=full(p,i,arms,drops,restore=i==1);assert x['phase']==('curtain' if i==4 else 'won')
            if i<4:press(p,'mainAction')
        shot(p,'curtain');p.reload();assert '谢幕' in p.locator('#instruction').inner_text()
        p.locator('#archive').click();exported={}
        for label in ['导出最近一场','导出四幕']:
            with p.expect_download() as d:
                p.get_by_role('button',name=label,exact=True).click()
            with open(d.value.path(),encoding='utf-8') as f: exported[label]=json.load(f)['records']
        assert len(exported['导出最近一场'])==1 and len(exported['导出四幕'])==4
        assert exported['导出最近一场'][0]==exported['导出四幕'][-1]
        logs.append({'curtain_exports':{'last_act':exported['导出最近一场'][0]['act']+1,'programme':[r['act']+1 for r in exported['导出四幕']]}})
        shot(p,'exports');p.keyboard.press('Escape')
        press(p,'mainAction')
        while p.locator('#forward').count():advance(p,1)
        assert p.locator('#mainAction').inner_text()=='返回舞台'
        press(p,'mainAction')
        if make_movie:
            # Record actual rendered frames from the saved four-act show in live timing.
            choose(p,'现场 ×1');p.clock.install(time="2026-01-01T00:00:00Z");p.clock.pause_at("2026-01-01T00:00:01Z")
            p.locator('#mainAction').dispatch_event('click')
            stage_box=p.locator('.theater').bounding_box()
            with tempfile.TemporaryDirectory() as tmp:
                frame=0
                while not p.get_by_role('button',name='返回舞台',exact=True).count():
                    p.screenshot(path=Path(tmp)/f'f{frame:04}.png',clip=stage_box,animations='allow')
                    p.clock.run_for(80);frame+=1
                    assert frame<450
                final=Path(tmp)/f'f{frame:04}.png'
                p.screenshot(path=final,clip=stage_box,animations='allow');frame+=1
                for _ in range(11):
                    shutil.copyfile(final,Path(tmp)/f'f{frame:04}.png');frame+=1
                subprocess.run(['ffmpeg','-loglevel','error','-y','-framerate','12.5','-i',str(Path(tmp)/'f%04d.png'),
                    '-vf','scale=800:-2','-c:v','libx264','-crf','24','-pix_fmt','yuv420p','-movflags','+faststart',str(OUT/'performance.mp4')],check=True)
                logs.append({'movie_frames':frame})
        m=context(True);shot(m,'mobile')
        out=full(m,1,[5],[3],True);assert out['phase']=='miss'
        expect(m.locator('#coaching')).to_contain_text('从第 6 拍提前到第 5 拍')
        expect(m.locator('#actions button').first).to_have_text('只重排接手')
        ruler=m.locator('#ruler').bounding_box();rail=m.locator('.trackRail').first.bounding_box()
        assert abs(ruler['x']-rail['x'])<=1 and abs(ruler['width']-rail['width'])<=1
        shot(m,'miss')
        # Repeat only the flyer. Checkpoint is the beat before the failed release.
        for i in range(2):
            press(m,'mainAction',True);assert state(m)['tick']==120
            advance(m,1,True);press(m,'mainAction',True)
            while state(m)['phase']=='fly':advance(m,1,True)
        assert state(m)['phase']=='over' and state(m)['falls']==3
        logs.append({'touch_three_falls':state(m)['phase']})
        press(m,'mainAction',True)
        out=full(m,1,[5],[3],True);assert out['phase']=='miss'
        old=list(out['drops']);press(m,'recatch',True);assert state(m)['tick']==120
        advance(m,2,True);press(m,'mainAction',True);press(m,'seal',True);press(m,'mainAction',True)
        while state(m)['phase']=='fly':advance(m,1,True)
        x=state(m);assert x['phase']=='won' and x['drops']==old
        logs.append({'touch_repaired_catcher':x['history'][-1],'preserved_flyer':old})
        expect(m.locator('#tracks .compare')).to_contain_text('放手 仍为 4')
        expect(m.locator('#tracks .compare')).to_contain_text('6–7 → 5–6.63')
        press(m,'playback',True)
        assert m.locator('.trackRail .catcher').count()==2 and m.locator('.trackRail .flyer').count()==2
        seek=m.locator('#seek');box=seek.bounding_box()
        m.touchscreen.tap(box['x']+box['width']*.75,box['y']+box['height']/2)
        expect(m.locator('#phase')).to_have_text('暂停');assert 0<int(seek.input_value())<int(seek.get_attribute('max'))
        moved=int(seek.input_value());shot(m,'replay-compare')
        seek.press('End');expect(m.locator('#instruction')).to_have_text('回放完成')
        seek.press('Home');expect(m.locator('#instruction')).to_have_text('重播两条动作轨')
        assert int(seek.input_value())==0
        press(m,'mainAction',True)
        while m.locator('#forward').count():advance(m,1,True)
        press(m,'mainAction',True);assert state(m)['phase']=='won' and state(m)['falls']==1
        logs.append({'mobile_replay_seek':moved,'same_act_comparison':'catcher 6 to 5; flyer stayed on 4','campaign_preserved':True})
        m.locator('#archive').tap()
        m.locator('#tapeFile').set_input_files({'name':'wrong.json','mimeType':'application/json','buffer':b'{}'})
        expect(m.locator('#dialogbody [role=status]')).to_contain_text('无法回放')
        with m.expect_download() as export:
            m.get_by_role('button',name='导出最近一场').tap()
        with open(export.value.path(),encoding='utf-8') as f: exported=json.load(f)
        assert exported['records'][0]['drops']==old
        m.locator('#tapeFile').set_input_files(ROOT/'examples/four-acts.json')
        m.locator('#forward').wait_for()
        while m.locator('#forward').count():advance(m,1,True)
        assert m.locator('#mainAction').inner_text()=='返回舞台'
        press(m,'mainAction',True);assert state(m)['phase']=='won'
        logs.append({'portable_records':'download verified; invalid JSON schema rejected; four-act fixture replayed'})
        other=context(True);out=full(other,1,[4],[4],True)
        assert out['phase']=='miss'
        expect(other.locator('#coaching')).to_contain_text('把放手从第 5 拍提前到第 4 拍')
        expect(other.locator('#actions button').first).to_have_text('只重试飞人')
        press(other,'mainAction',True);advance(other,1,True);press(other,'mainAction',True)
        while state(other)['phase']=='fly':advance(other,1,True)
        fixed=state(other);assert fixed['phase']=='won' and fixed['windows']==out['windows']
        logs.append({'touch_repaired_flyer':fixed['history'][-1],'preserved_catcher':out['windows']})
        absent=context(True);out=full(absent,1,[],[],True)
        expect(absent.locator('#coaching')).to_contain_text('两角这样配合')
        press(absent,'both',True);assert state(absent)['phase']=='record' and state(absent)['falls']==1
        logs.append({'both_inputs_missing':'two-role retake opened with one fall retained'})
        live=context();choose(live,'现场 ×1');live.clock.install();press(live,'mainAction')
        live.clock.run_for(2000);press(live,'mainAction');press(live,'seal');press(live,'mainAction')
        live.clock.run_for(1500);press(live,'mainAction');live.clock.run_for(350);shot(live,'flight')
        live.clock.run_for(1100);assert state(live)['phase']=='won',state(live)
        logs.append({'realtime':state(live)['history'][-1]})
        live.add_init_script("localStorage.setItem('the-last-catch.v1','invalid storage')");live.reload()
        assert '先为搭档' in live.locator('#instruction').inner_text()
        for rate in [30,60,120]:
            f=context(rate=rate);choose(f,'现场 ×1')
            f.locator('#archive').click()
            f.locator('#tapeFile').set_input_files(ROOT/'examples/four-acts.json')
            expect(f.locator('#instruction')).to_have_text('重播两条动作轨')
            frames=f.evaluate("""() => {
              let i=0;
              while(document.getElementById('instruction').textContent!=='回放完成' && i<4000){
                window.testFrame();i++;
              }
              return i;
            }""")
            expect(f.locator('#explain')).to_have_text('成功 4 / 4 幕。')
            logs.append({'browser_frame_rate':rate,'frames':frames,'result':'4/4'})
            f.context.close()
        browser.close()
    server.shutdown()
    assert not errors,errors
    (OUT/'browser.json').write_text(json.dumps({'browser':'Chromium','cases':logs,'page_errors':errors},ensure_ascii=False,indent=2)+'\n')
    print('Passed desktop four-act play, saved resume, replay, three mobile misses, selective retry, recovery and real-time play.')
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--movie',action='store_true')
    run(parser.parse_args().movie)
