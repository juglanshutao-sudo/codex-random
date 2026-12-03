"""Import the four legal score states, read their PDF and check reopening."""
import argparse
import json
import os
import subprocess
import tempfile
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument('--observe-v1',action='store_true')
args=parser.parse_args()
evidence=root/'evidence'/json.loads((root/'project.json').read_text())['version'].lower()
cases=[
    ('blank',[],'空白排练谱'),
    ('prefix',[['T','hold']],'排练中'),
    ('missed',[['hold','hold']]*3,'亮灯未就位'),
    ('won',[['T','hold'],['flip','hold'],['C','hold']],'亮灯成功'),
]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(root)))
Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/index.html'
with sync_playwright() as driver,tempfile.TemporaryDirectory() as temp:
    browser=driver.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'))
    page=browser.new_page(viewport={'width':1280,'height':880})
    page.goto(url)
    for key,cmd,label in cases:
        data=json.dumps(cmd).encode()
        page.set_input_files('#upload',{'name':'score.json','mimeType':'application/json','buffer':data})
        page.wait_for_function("document.querySelector('#notice').textContent.includes('导入')")
        screen=page.locator('#condition').inner_text()
        notice=page.locator('#notice').inner_text()
        count=page.locator('#count').inner_text()
        path=Path(temp)/(key+'.pdf')
        page.pdf(path=path,print_background=True,prefer_css_page_size=True)
        sheet=page.locator('.sheet').first.text_content()
        strip=lambda txt: ''.join(txt.split())
        expected_in_pdf=[]
        for n in (1,2):
            decoded=subprocess.check_output(['pdftotext','-f',str(n),'-l',str(n),str(path),'-'],text=True)
            expected_in_pdf.append(label in strip(decoded))
        print(json.dumps(dict(case=key,input=cmd,screen=screen,import_receipt=notice,counter=count,
                        pdf_page1_and_page2=expected_in_pdf,print_label=sheet.partition('截止')[2].split('拍')[1][:16]),ensure_ascii=False))
        if not args.observe_v1:
            assert label in screen and label in notice and all(expected_in_pdf)
            assert '已发令' in count and ('下一拍' in screen)==(key in ('blank','prefix'))
            assert page.locator('#go').is_disabled()==(key in ('missed','won'))
            if key=='missed':
                assert '撤回' in notice and '继续排练' not in notice
                (evidence/'missed.pdf').write_bytes(path.read_bytes())
            page.reload()
            assert label in page.locator('#condition').inner_text()
            if key=='missed':
                page.click('#undo')
                assert '排练中' in page.locator('#condition').inner_text() and not page.locator('#go').is_disabled()
        page.click('#reset')
    browser.close()
server.shutdown()
