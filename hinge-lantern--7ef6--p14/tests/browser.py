"""Exercise delivered controls in installed Chromium; captures are optional."""
import argparse
import json
import shutil
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('--capture', type=Path)
args = parser.parse_args()
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass
server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=root))
threading.Thread(target=server.serve_forever, daemon=True).start()
url = f'http://127.0.0.1:{server.server_port}/'
result = {}
try:
    with sync_playwright() as pw, TemporaryDirectory() as tmp:
        browser = pw.chromium.launch(executable_path=shutil.which('chromium'), args=['--no-sandbox'])
        for mobile in (False, True):
            name = 'mobile' if mobile else 'desktop'
            size = {'width':390,'height':844} if mobile else {'width':1280,'height':850}
            context=browser.new_context(viewport=size, has_touch=mobile, is_mobile=mobile, reduced_motion='reduce' if mobile else 'no-preference')
            page=context.new_page()
            errors=[]
            page.on('pageerror', lambda err: errors.append(str(err)))
            page.goto(url);page.wait_for_selector('#art > g polygon',state='visible')
            if args.capture:
                args.capture.mkdir(exist_ok=True,parents=True)
                page.screenshot(path=args.capture/f'{name}.png',full_page=True)
            assert page.locator('#amount').inner_text()=='38%'
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
            act=lambda selector: page.locator(selector).tap() if mobile else page.locator(selector).click()
            positions={k:round(page.locator('#'+k).bounding_box()['y'],1) for k in ['swap','capture']}
            if mobile:
                assert max(positions.values())+42<size['height'],positions
                art=page.locator('#art').bounding_box()
                page.touchscreen.tap(art['x']+8,art['y']+45)
                act('#right')
            else:
                art=page.locator('#art').bounding_box()
                page.mouse.move(art['x']+24,art['y']+65);page.mouse.down()
                page.mouse.move(art['x']+88,art['y']+87,steps=5);page.mouse.up()
            # Locate an exposed cut with real SVG hit-testing, then use a physical pointer.
            point=page.evaluate("""() => {
              const opts=[...document.getElementById('join').options].map(o=>o.value);
              for (const e of document.querySelectorAll('path[data-edge]')) {
                if (!opts.includes(e.dataset.edge)||e.dataset.edge===document.getElementById('join').value) continue;
                const xy=e.getPointAtLength(e.getTotalLength()*.5).matrixTransform(e.getScreenCTM());
                if(document.elementFromPoint(xy.x,xy.y)?.dataset.edge===e.dataset.edge) return [xy.x,xy.y,e.dataset.edge];
              }
            }""")
            assert point, 'Expected an exposed seam'
            if mobile: page.touchscreen.tap(point[0],point[1])
            else: page.mouse.click(point[0],point[1])
            assert page.input_value('#join')==point[2]
            slider=page.locator('#opening').bounding_box()
            start=slider['x']+slider['width']*.38
            end=slider['x']+slider['width']*.74
            mid=slider['y']+slider['height']/2
            if mobile:
                touch=context.new_cdp_session(page)
                for kind,x in [('touchStart',start),('touchMove',end),('touchEnd',end)]:
                    touch.send('Input.dispatchTouchEvent',{'type':kind,'touchPoints':[] if kind=='touchEnd' else [{'x':x,'y':mid}]})
                touch.detach()
            else:
                page.mouse.move(start,mid);page.mouse.down();page.mouse.move(end,mid,steps=8);page.mouse.up()
            drag_opening=int(page.input_value('#opening'))
            assert 68<=drag_opening<=80,drag_opening
            act('#oblique')
            page.locator('#opening').focus();page.keyboard.press('End')
            assert page.locator('#amount').inner_text()=='100%'
            act('#top')
            page.select_option('#join',index=2); joined=page.input_value('#join')
            page.select_option('#release',index=0); dropped=page.input_value('#release')
            act('#swap')
            assert page.input_value('#join')==dropped and page.input_value('#release')==joined
            # An uncaptured exchange must survive tapping the active form.
            act('#oblique')
            assert page.input_value('#join')==dropped and page.input_value('#release')==joined, 'Active form reset the edited tree'
            act('#capture')
            if args.capture and not mobile:
                page.screenshot(path=args.capture/'exchanged.png',full_page=True)
            with page.expect_download() as download: act('#save')
            data=Path(tmp)/f'{name}.json';download.value.save_as(data)
            saved=json.loads(data.read_text());assert len(saved['cues'])==4
            assert saved['current']['solid']=='oblique' and saved['current']['opening']==100
            assert joined in saved['current']['tree'] and dropped not in saved['current']['tree']
            act('#cube');act('#remove')
            page.locator('#file').set_input_files(data)
            page.wait_for_function("document.querySelector('#status').textContent.includes('Opened score with 4')")
            assert page.locator('#oblique').get_attribute('aria-pressed')=='true'
            page.locator('#file').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':b'{}'})
            page.wait_for_function("document.querySelector('#status').textContent.includes('Could not open')")
            assert page.locator('#oblique').get_attribute('aria-pressed')=='true'
            page.locator('#file').set_input_files(root/'examples/amber-to-oblique.json')
            page.wait_for_function("document.querySelector('#status').textContent.includes('Opened score')")
            act('#play')
            page.wait_for_function("!!document.querySelector('#status').textContent.match(/Replay complete|Reduced motion/)",timeout=12000)
            assert 'overlap ·' in page.locator('#net').inner_text()
            assert page.locator('#amount').inner_text()=='100%'
            replay_message=page.locator('#status').inner_text()
            overlapping_endpoint=page.locator('#net').inner_text()
            before_tree=json.loads((root/'examples/amber-to-oblique.json').read_text())['cues'][-1]['tree']
            act('#suggest')
            assert page.locator('#plan-art polygon').count()==6
            first_candidate=(page.input_value('#join'), page.input_value('#release'))
            act('#suggest')
            different_candidate=(page.input_value('#join'), page.input_value('#release'))
            assert first_candidate!=different_candidate
            assert page.locator('#net').inner_text()==overlapping_endpoint
            with page.expect_download() as candidate_download: act('#save')
            preview_save=Path(tmp)/f'{name}-preview.json';candidate_download.value.save_as(preview_save)
            assert json.loads(preview_save.read_text())['current']['tree']==before_tree
            candidate_note=page.locator('#plan-note').inner_text()
            if args.capture:
                page.screenshot(path=args.capture/f'{name}-clear-preview.png',full_page=True)
            act('#swap')
            assert 'no panel overlap' in page.locator('#net').inner_text()
            assert page.locator('#alternatives').is_hidden()
            act('#swap')
            assert page.locator('#net').inner_text()==overlapping_endpoint
            assert not errors,errors
            result[name]={'viewport':size,'control_y':positions,'uncaptured_reselect_preserved':True,'saved_poses':len(saved['cues']),'tapped_edge':point[2],'drag_opening':drag_opening,'joined':joined,'released':dropped,'replay':replay_message,'endpoint':overlapping_endpoint,'clear_option':candidate_note,'preview_kept_tree':True,'applied_clear_and_reversed':True,'page_errors':errors}
            context.close()
        short=browser.new_context(viewport={'width':360,'height':640},has_touch=True,is_mobile=True)
        phone=short.new_page();phone.goto(url);phone.wait_for_selector('#art > g polygon')
        spots={key:phone.locator('#'+key).bounding_box() for key in ['swap','capture']}
        assert all(b['y']+b['height']<=640 for b in spots.values()),spots
        phone.locator('#swap').tap();phone.locator('#capture').tap()
        assert phone.locator('#cues button').count()==4 and phone.evaluate('scrollY')==0
        result['short_phone']={'viewport':[360,640],'action_bottom':round(max(b['y']+b['height'] for b in spots.values()),1),'exchanged_and_recorded_without_scroll':True}
        short.close()
        browser.close()
finally:
    server.shutdown();server.server_close()
print(json.dumps(result,indent=2))
