"""Record live wheel turns; reopen the actual export; audit replay and pause timing."""
import argparse
import io
import json
import math
import shutil
import sys
from pathlib import Path
from tempfile import gettempdir
from statistics import mean
from PIL import Image, ImageChops, ImageStat
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from local_server import serving

def pos(page):
    return int(page.locator('#window').get_attribute('aria-valuenow'))

def stage_image(page):
    return Image.open(io.BytesIO(page.locator('#window').screenshot())).convert('RGB')

def crop_inner(img):
    return img.crop((4,4,img.width-4,img.height-4))

def run(out,example=None):
    errors=[]
    with serving(ROOT) as origin, sync_playwright() as p:
        browser=p.chromium.launch(executable_path=shutil.which('chromium'))
        page=browser.new_page(viewport={'width':1280,'height':900})
        page.on('pageerror',lambda err:errors.append(str(err)))
        page.goto(origin)
        page.evaluate('document.fonts.ready')
        score_btn=page.locator('#rec-start')
        score_btn.click()
        assert page.locator('#stage-action').is_visible()
        page.wait_for_timeout(450)
        wheel=page.locator('#wheel').bounding_box()
        cx=wheel['x']+wheel['width']/2;cy=wheel['y']+wheel['height']/2
        cur_angle=0
        def rotary(amount,n):
            nonlocal cur_angle
            page.mouse.move(cx+23*math.cos(cur_angle),cy+23*math.sin(cur_angle))
            page.mouse.down()
            for j in range(1,n+1):
                a=cur_angle+amount*2*math.pi*j/n
                page.mouse.move(cx+23*math.cos(a),cy+23*math.sin(a))
            page.mouse.up();cur_angle+=amount*2*math.pi
        references={0:stage_image(page)}
        for stop in range(1,5):
            rotary(1,30)
            assert abs(pos(page)-760*stop)<3
            references[pos(page)]=stage_image(page)
            page.wait_for_timeout(400)
            if stop in (1,3):
                rotary(-.1,5)
                page.wait_for_timeout(280)
                rotary(.1,5)
                page.wait_for_timeout(220)
            if stop==2:page.screenshot(path=out/'recording.png',full_page=True)
        page.locator('#stage-action').click()
        assert pos(page)==3040
        assert page.locator('#rec-time').text_content().split(' / ')[0]==page.locator('#rec-time').text_content().split(' / ')[1]
        with page.expect_download() as dl:page.locator('#rec-save').click()
        downloaded=Path(dl.value.path()).read_bytes()
        take=json.loads(downloaded)
        (out/'live.ferry.json').write_bytes(downloaded)
        if example:example.write_bytes(downloaded)
        events=take['events'];duration=take['duration_ms']
        assert len(events)>105 and events[0]==[0,0] and events[-1][1]==3040
        turns=sum(events[i+1][1]<events[i][1] for i in range(len(events)-1))
        assert turns>=8
        assert max(b[0]-a[0] for a,b in zip(events,events[1:]))>380
        assert duration-events[-1][0]>370
        page.reload()
        assert page.locator('#rec-state').text_content()=='上次的手摇谱'
        other=browser.new_context(viewport={'width':1280,'height':900})
        replay=other.new_page();replay.goto(origin)
        replay.on('pageerror',lambda err:errors.append(str(err)))
        assert replay.locator('#rec-play').is_disabled()
        replay.locator('#rec-file').set_input_files(out/'live.ferry.json')
        replay.wait_for_function("document.querySelector('#rec-state').textContent.includes('已打开')")
        # Audit the full run in the browser animation clock. The range readout and the
        # transformed art are inspected together, independent of JS controller state.
        replay.evaluate('''() => {
          window.visualTrace=[];
          function observe() {
            const win=document.querySelector('#window'), rail=document.querySelector('#rec-state');
            if(rail.textContent==='回放中' || rail.textContent==='演出结束') {
              const art=document.querySelector('.paper'), m=new DOMMatrix(getComputedStyle(art).transform);
              const scroll=-m.e*3840/art.getBoundingClientRect().width;
              window.visualTrace.push([Number(document.querySelector('#rec-seek').value),scroll,Number(win.getAttribute('aria-valuenow'))]);
            }
            window.requestAnimationFrame(observe);
          }
          observe();
        }''')
        replay.locator('#rec-play').click()
        replay.wait_for_timeout(220)
        replay.locator('#stage-action').click()
        p1=pos(replay);t1=int(replay.locator('#rec-seek').input_value())
        replay.wait_for_timeout(260)
        assert pos(replay)==p1 and int(replay.locator('#rec-seek').input_value())==t1
        replay.locator('#stage-action').click()
        replay.wait_for_timeout(600)
        replay.screenshot(path=out/'replay.png',full_page=True)
        replay.wait_for_function("document.querySelector('#rec-state').textContent==='演出结束'",timeout=duration+3000)
        observed=replay.evaluate('window.visualTrace')
        assert len(observed)>100
        def predicted(t):
            return next(value for when,value in reversed(events) if when<=t)
        errors_x=[abs(predicted(t)-actual) for t,actual,_ in observed]
        assert max(errors_x)<.03,max(errors_x)
        assert all(abs(round(predicted(t))-accessible)<=1 for t,_,accessible in observed)
        assert pos(replay)==3040
        # Compare actual pixels at all five stops after seeking the imported score.
        mae=[]
        for value,img in references.items():
            ts=next(ms for ms,x in events if abs(value-x)<.1)
            replay.locator('#rec-seek').evaluate('(n,t)=>{n.value=t;n.dispatchEvent(new Event("input"))}',ts)
            assert pos(replay)==value
            restored=stage_image(replay)
            err=mean(ImageStat.Stat(ImageChops.difference(crop_inner(img),crop_inner(restored))).mean)
            assert err<.05,err
            mae.append(round(err,5))
        # Invalid files preserve the loaded score and an ordinary manual movement
        # during playback relinquishes the stage immediately.
        for bad in [b'{',b'{"format":"ferry-scroll/1","duration_ms":40,"events":[[0,0],[0,2]]}',
                    b'{"format":"ferry-scroll/1","duration_ms":40,"events":[[0,4000]]}']:
            replay.locator('#rec-file').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':bad})
            replay.wait_for_function("document.querySelector('#rec-state').textContent.startsWith('无法打开')")
            assert not replay.locator('#rec-play').is_disabled()
        replay.locator('#rec-seek').focus();replay.keyboard.press('Home')
        replay.locator('#rec-play').click();replay.locator('#window').focus();replay.keyboard.press('ArrowRight')
        assert replay.locator('#rec-state').text_content()=='已转为手动'
        at=pos(replay);replay.wait_for_timeout(180);assert pos(replay)==at
        replay.set_viewport_size({'width':390,'height':844})
        assert replay.evaluate('document.documentElement.scrollWidth<=innerWidth')
        replay.locator('#rec-seek').focus();replay.keyboard.press('End')
        replay.screenshot(path=out/'score-narrow.png',full_page=True)
        assert not errors,errors
        browser.close()
    result={'duration_ms':duration,'recorded_changes':len(events),'reverse_changes':turns,
            'longest_gap_ms':max(b[0]-a[0] for a,b in zip(events,events[1:])),
            'tail_hold_ms':duration-events[-1][0],'paused_at_ms':t1,
            'replay_frames_observed':len(observed),'max_live_art_error_units':round(max(errors_x),6),
            'five_seeked_pixel_MAE':mae,'invalid_files_rejected':3,
            'browser_errors':errors}
    (out/'score-results.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--output',type=Path,default=Path(gettempdir())/'ferry-scroll-score')
    p.add_argument('--example',type=Path)
    args=p.parse_args();args.output.mkdir(exist_ok=True,parents=True)
    run(args.output,args.example)
