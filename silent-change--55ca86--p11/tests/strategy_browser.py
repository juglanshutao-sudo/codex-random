"""Exercise the visible decision matrix, download a branch, import it and print the two crew cards."""
import json
import os
import subprocess
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]; evidence=root/'evidence'/'v3';demo=root/'demo'
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(root)))
Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/index.html'
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'))
    for label,width,height,touch in [('desktop',1440,900,False),('touch',390,844,True)]:
        page=browser.new_page(viewport={'width':width,'height':height},has_touch=touch,is_mobile=touch)
        errors=[];page.on('pageerror',lambda error:errors.append(str(error)))
        page.goto(url);page.select_option('#plot','lights-up')
        score=json.loads((demo/'lights-up.json').read_text())
        for a,b in score:
            page.select_option('#act0',a);page.select_option('#act1',b);page.click('#go')
        page.locator('#strategy summary').click()
        page.select_option('#studyBeat','5')
        assert page.locator('.on-time').count()==2 and page.locator('.conflict').count()==4
        page.get_by_role('button',name='铜原位候令，绒原位候令，误期',exact=True).click()
        assert '第 7 拍' in page.locator('#studyReason').inner_text() and page.locator('#branchExport').is_hidden()
        page.get_by_role('button',name='铜推至台心，绒推至转台，冲突',exact=True).click()
        assert '对穿' in page.locator('#studyReason').inner_text()
        page.get_by_role('button',name='铜翻面，绒推至右台，1 条',exact=True).click()
        assert '续谱有 1 条' in page.locator('#studyReason').inner_text()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        page.evaluate("document.getElementById('strategy').scrollIntoView({block:'center'})")
        page.screenshot(path=evidence/('strategy-'+label+'.png'))
        with page.expect_download() as save:page.click('#branchExport')
        alternate=json.loads(Path(save.value.path()).read_text())
        assert alternate!=score and alternate[:-2]==score[:-2] and alternate[-2:]==[['flip','R'],['C','hold']]
        # Commit only through the normal import control. Until then, the original remains intact.
        assert page.evaluate("JSON.parse(localStorage.getItem('silent-change-v1.lights-up'))")==score
        path=demo/'lights-up-alternate.json'
        if label=='desktop':path.write_text(json.dumps(alternate,indent=2)+'\n')
        page.set_input_files('#upload',path)
        page.wait_for_function("document.querySelector('#notice').textContent.includes('导入验解通过')")
        page.reload();assert '亮灯成功' in page.locator('#condition').inner_text()
        assert '绒组由台心推至右台' in page.locator('#log .row').nth(4).inner_text()
        if label=='desktop':
            pdf=demo/'lights-up-alternate-called.pdf'
            page.pdf(path=pdf,print_background=True,prefer_css_page_size=True)
            text=subprocess.check_output(['pdftotext','-f','2','-l','2','-layout',str(pdf),'-'],text=True)
            text=''.join(text.split());assert '5.推至右台' in text and '6.原位候令' in text
        assert not errors,errors
        print(label,'5th beat × 16 combinations; tested missed deadline, head-on conflict, distinct winning branch, saved, reimported and reopened. Original preserved until import.')
        page.close()
    browser.close()
server.shutdown()
