"""Open, edit and exchange a long rehearsal book through two real browser engines."""
import argparse
import hashlib
import json
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from playwright.sync_api import sync_playwright, expect
import shutil

parser=argparse.ArgumentParser()
parser.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1])
parser.add_argument('--baseline',action='store_true')
args=parser.parse_args()
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):
        pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(args.root)))
Thread(target=server.serve_forever,daemon=True).start()
origin=f'http://127.0.0.1:{server.server_port}/index.html'
def scene(i):
    people=[]
    for j in range(4):
        marks=[]
        for k in range(128):
            line=f'第{i+1}场 / {j+1}号演员 / 定点{k+1}。'
            marks.append(dict(t=k,x=j*2+1,y=2+k%2,cue=(line+'等门外最后一盏灯亮再回头。'*24)[:240]))
        people.append(dict(name=f'角色{j+1}',radius=.25,marks=marks))
    return dict(name=f'巡演场{i+1}',width=12,depth=10,sets=[],actors=people)
def open_book(page,path):
    with page.expect_file_chooser() as selected:
        page.locator('#open').click()
    selected.value.set_files(str(path))
def save(page,path):
    with page.expect_download() as event:
        page.locator('#save').click()
    event.value.save_as(path)
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
report=[]
with TemporaryDirectory() as temp,sync_playwright() as pw:
    work=Path(temp)
    book=dict(format='blocking-folio/1',title='巡演长本',scenes=[scene(i) for i in range(10 if args.baseline else 20)])
    src=work/'巡演长本.json'
    src.write_text(json.dumps(book,ensure_ascii=False,separators=(',',':')))
    report.append({'scenes':len(book['scenes']),'input_bytes':src.stat().st_size,'marks':len(book['scenes'])*512})
    for name in (['chromium'] if args.baseline else ['chromium','firefox']):
        engine=getattr(pw,name)
        opts={'executable_path':shutil.which('chromium'),'args':['--no-sandbox']} if name=='chromium' else {}
        browser=engine.launch(**opts)
        page=browser.new_page(accept_downloads=True)
        errors=[]
        page.on('pageerror',lambda error:errors.append(str(error)))
        page.goto(origin)
        open_book(page,src)
        expect(page.locator('#scenePicker option')).to_have_count(len(book['scenes']))
        saved=work/(name+'-saved.json')
        if not args.baseline:
            page.locator('#scenePicker').select_option(str(len(book['scenes'])-1))
            page.locator('#cueList .cue').last.click()
            line='最后一个定点，已由 '+name+' 复核。'
            page.locator('#cue').fill(line)
            page.locator('#apply').click()
            book['scenes'][-1]['actors'][-1]['marks'][-1]['cue']=line
        save(page,saved)
        assert json.loads(saved.read_text())==book
        open_book(page,args.root/'examples/last-ferry.json')
        expect(page.locator('#sceneTitle')).to_have_text('候船室')
        open_book(page,saved)
        if args.baseline:
            expect(page.locator('#status')).to_contain_text('文件超过 4 MB')
            report.append({'browser':browser.version,'saved_bytes':saved.stat().st_size,'error':page.locator('#status').inner_text()})
            browser.close()
            break
        expect(page.locator('#scenePicker option')).to_have_count(20)
        for si,sc in enumerate(book['scenes']):
            page.locator('#scenePicker').select_option(str(si))
            expect(page.locator('#sceneTitle')).to_have_text(sc['name'])
            expect(page.locator('#cueList .cue')).to_have_count(512)
            expect(page.locator('#cast .entry')).to_have_count(4)
        expect(page.locator('#status')).to_contain_text('已存本机')
        page.reload()
        expect(page.locator('#scenePicker option')).to_have_count(20)
        reopened=work/(name+'-reopened.json')
        save(page,reopened)
        assert json.loads(reopened.read_text())==book
        assert digest(saved)==digest(reopened)
        bad=work/'bad.json'
        bad.write_text(json.dumps({**book,'scenes':book['scenes']+[book['scenes'][0]]},ensure_ascii=False,separators=(',',':')))
        open_book(page,bad)
        expect(page.locator('#status')).to_contain_text('每册应有 1–20 场')
        too_big=work/'too-big.json'
        with too_big.open('wb') as f: f.truncate(32*1024*1024+1)
        open_book(page,too_big)
        expect(page.locator('#status')).to_contain_text('32 MiB')
        expect(page.locator('#scenePicker option')).to_have_count(20)
        assert not errors, errors
        report.append({'engine':name,'version':browser.version,'saved_bytes':saved.stat().st_size,'sha256':digest(saved),'reopened_all_fields':True,'each_scene_cast_and_marks':True,'indexed_db_reload':True,'rejected_scene_21_and_32MiB_plus_one':True,'page_errors':errors})
        src=saved
        browser.close()
server.shutdown()
print(json.dumps(report,ensure_ascii=False,indent=2))
