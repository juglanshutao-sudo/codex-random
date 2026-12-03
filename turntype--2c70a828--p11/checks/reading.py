"""Drive the hidden-word reading desk, a repair, and a portable review session."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import os
import shutil
import threading

from playwright.sync_api import sync_playwright
from browser import ROOT, server, state, dot, download, xml_dots

OUT=Path(os.environ.get('TURNTYPE_EVIDENCE',ROOT/'evidence/v3'))
OUT.mkdir(parents=True,exist_ok=True)


def operate(browser,url,mobile):
    view={'width':390,'height':844} if mobile else {'width':1366,'height':900}
    page=browser.new_page(viewport=view,device_scale_factor=1,is_mobile=mobile,has_touch=mobile)
    page_errors=[]
    page.on('pageerror',lambda ex:page_errors.append(str(ex)))
    press=lambda selector: page.locator(selector).tap() if mobile else page.locator(selector).click()
    page.goto(url)
    press('#new');press('[data-sample=no]')
    original=state(page)['project']
    press('#read-open')
    entry=page.locator('#reading-dialog')
    assert page.locator('#read-result').is_hidden()
    assert not any(w in entry.inner_text() for w in ('NO','ON'))
    assert not entry.locator('svg title').count()
    assert set(entry.locator('#read-front-art rect').evaluate_all("(r)=>r.map(x=>x.getAttribute('x')+','+x.getAttribute('y'))")) == {
        f'{9*i+x},{y}' for i,glyph in enumerate(original['grids']) for y,row in enumerate(glyph) for x,cell in enumerate(row) if cell=='1'}
    prefix='mobile' if mobile else 'desktop'
    page.screenshot(path=OUT/(prefix+'-blind.png'))
    page.locator('#read-front').fill('N')
    page.locator('#read-back').fill('?N')
    press('#read-form button[type=submit]')
    assert '2 个' in page.locator('#read-error').inner_text()
    page.locator('#read-front').fill('no')
    press('#read-form button[type=submit]')
    assert '1 个' in page.locator('#read-summary').inner_text()
    repair=page.locator('.repair-list button')
    assert repair.count()==1 and '? → O' in repair.inner_text()
    page.screenshot(path=OUT/(prefix+'-findings.png'))
    record_path=OUT/(prefix+'-session.turntype-proof.json')
    download(page,'#read-save',record_path)
    record=json.loads(record_path.read_text())
    assert record['readings']=={'front':'NO','back':'?N'} and record['project']==original
    press('.repair-list button')
    active=state(page)
    assert active['turned'] and active['selected']==0
    press('#erase')
    before_peer=page.locator('#peer rect').count()
    dot(page,1,1,touch=mobile)
    assert page.locator('#peer rect').count()==before_peer-1
    edited=state(page)['project']
    assert original['grids'][1][7][5]=='1' and edited['grids'][1][7][5]=='0'
    press('#peer-flip')
    assert not state(page)['turned'] and state(page)['selected']==1
    if mobile:
        page.locator('#board').scroll_into_view_if_needed()
        page.screenshot(path=OUT/'mobile-repair.png')
    else:
        page.screenshot(path=OUT/'desktop-repair.png',full_page=True)
    with TemporaryDirectory(prefix='turntype-reads-') as td:
        tmp=Path(td)
        download(page,'#export',tmp/'front.svg');press('#peer-flip')
        download(page,'#export',tmp/'back.svg')
        front,w,h=xml_dots(tmp/'front.svg');back,w2,h2=xml_dots(tmp/'back.svg')
        assert (w,h)==(w2,h2) and {(w-1-x,h-1-y) for x,y in front}==back
        if not mobile:
            shutil.copyfile(tmp/'front.svg',OUT/'repaired-front.svg')
            shutil.copyfile(tmp/'back.svg',OUT/'repaired-back.svg')
        download(page,'#save',tmp/'edited.json')
        page.locator('#file').set_input_files(record_path)
        page.locator('#reading-dialog[open] #read-result').wait_for()
        assert state(page)['project']==original and '? → O' in repair.inner_text()
        press('#read-close')
        page.locator('#file').set_input_files(tmp/'edited.json')
        page.wait_for_function("document.querySelector('#status').textContent.includes('已打开工程')")
        assert state(page)['project']==edited
        if not mobile:shutil.copyfile(tmp/'edited.json',OUT/'repaired.turntype.json')
        invalid={**record,'readings':{'front':'NO','back':'X'}}
        bad=tmp/'invalid.json';bad.write_text(json.dumps(invalid))
        page.locator('#file').set_input_files(bad)
        page.wait_for_function("document.querySelector('#status').textContent.includes('打开失败')")
        assert state(page)['project']==edited
    assert not page_errors and page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    page.close()
    return {'viewport':view,'scripted_readings':record['readings'],'mismatch_side':'back','mismatch_slot_1based':1,
            'repaired_front_slot_1based':2,'changed_front_xy_0based':[5,7],'svg_ink_cells_per_side':len(front),
            'rotated_svg_differences':0,'record_reopened':True,'repaired_project_reopened':True,'bad_record_preserves_edits':True}


if __name__=='__main__':
    with server(0) as http,sync_playwright() as pw:
        threading.Thread(target=http.serve_forever,daemon=True).start()
        browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
        results={'browser':browser.version,'method':'Scripted trial responses verify the workflow; no reader accuracy study.',
                 'runs':[operate(browser,f'http://127.0.0.1:{http.server_port}/',is_mobile) for is_mobile in [False,True]]}
        browser.close()
    (OUT/'verification.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(results,ensure_ascii=False))
