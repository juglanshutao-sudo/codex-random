"""Real input regression for the picker. --old records the original touch fall-through."""
import argparse
import json
import shutil
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from playwright.sync_api import expect, sync_playwright

parser=argparse.ArgumentParser()
parser.add_argument('output',type=Path)
parser.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1])
parser.add_argument('--old',action='store_true')
args=parser.parse_args()
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):
        pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(args.root)))
Thread(target=server.serve_forever,daemon=True).start()
trace="""window.traces=[]; for(const type of ['pointerdown','pointerup','touchend','click','keydown'])
 document.addEventListener(type,e=>traces.push({type,tag:e.target.tagName,
 button:e.target.closest('button')?.textContent?.trim(),key:e.key}),true);"""
results=[]
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
    version=browser.version
    for count in ([3] if args.old else [3,2]):
        for mode in (['touch'] if args.old else ['touch','mouse','keyboard']):
            p=browser.new_page(viewport={'width':360,'height':740},has_touch=(mode=='touch'),is_mobile=(mode=='touch'))
            p.goto(f'http://127.0.0.1:{server.server_port}/index.html')
            names=['青衣','船工','巡夜人'][:count]
            actors=[dict(name=n,radius=.25,marks=[dict(t=0,x=6,y=4,cue=n+'开幕')]) for n in names]
            project=dict(format='blocking-folio/1',title='同位复核',scenes=[dict(name='同位复核',width=12,depth=8,actors=actors,sets=[])])
            expect(p.locator('#sceneTitle')).to_have_text('候船室')
            p.locator('#file').set_input_files({'name':'tri.json','mimeType':'application/json','buffer':json.dumps(project,ensure_ascii=False).encode()})
            expect(p.locator('#sceneTitle')).to_have_text('同位复核')
            p.locator('#board').scroll_into_view_if_needed()
            p.evaluate(trace)
            for index,name in enumerate(names[:1] if args.old else names):
                foot=p.locator('#board [data-actor="0"] circle').first.bounding_box()
                pos=[round(foot['x']+foot['width']/2),round(foot['y']+foot['height']/2)]
                p.evaluate('traces.length=0')
                if mode=='keyboard':
                    p.locator('.warning').first.focus()
                    p.keyboard.press('Enter')
                    p.locator('#pickAt').focus()
                    p.keyboard.press('Enter')
                elif mode=='touch':
                    p.touchscreen.tap(*pos)
                else:
                    p.mouse.click(*pos)
                p.wait_for_timeout(350)
                events=p.evaluate('traces.slice()')
                result={'actors':count,'mode':mode,'intended':name,'coordinates':pos,'first_activation':events}
                if args.old:
                    assert p.locator('#dialog').is_visible() and not p.locator('#pickDialog').is_visible()
                    result['unintended_actor']=p.locator('#fields .wide').first.inner_text().strip()
                    results.append(result)
                    continue
                expect(p.locator('#pickDialog')).to_be_visible()
                expect(p.locator('#dialog')).not_to_be_visible()
                expect(p.locator('#choices button')).to_have_count(count)
                if index==0 and count==3 and mode=='touch':
                    p.screenshot(path=args.output.parent/'three-role-picker.png')
                choice=p.locator('#choices button').nth(index)
                if mode=='keyboard':
                    choice.focus();p.keyboard.press('Enter')
                elif mode=='touch':
                    choice.tap()
                else:
                    choice.click()
                expect(p.locator('#pickDialog')).not_to_be_visible()
                expect(p.locator('#dialog')).to_be_visible()
                expect(p.locator('#fields')).to_contain_text(name)
                expect(p.locator('#cue')).to_have_value(name+'开幕')
                result['selected']=name
                results.append(result)
                if mode=='keyboard':p.keyboard.press('Escape')
                elif mode=='touch':p.locator('#cancel').tap()
                else:p.locator('#cancel').click()
            p.close()
    browser.close()
server.shutdown()
args.output.write_text(json.dumps({'chromium':version,'cases':results},ensure_ascii=False,indent=2)+'\n')
print(len(results),'real input cases')
