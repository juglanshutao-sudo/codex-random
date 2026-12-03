"""Exercise the actual web page and measure the exported SVG in Chromium."""
import argparse
import json
import shutil
import tempfile
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright

BASE = Path(__file__).resolve().parents[1]

@contextmanager
def site(path):
    class QuietHandler(SimpleHTTPRequestHandler):
        def log_message(self,*args): pass
    with ThreadingHTTPServer(('127.0.0.1',0),partial(QuietHandler,directory=str(path))) as server:
        thread=Thread(target=server.serve_forever,daemon=True)
        thread.start()
        try: yield f'http://127.0.0.1:{server.server_port}/'
        finally: server.shutdown()

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--site',type=Path,default=BASE)
    parser.add_argument('--out',type=Path)
    parser.add_argument('--baseline',action='store_true')
    parser.add_argument('--v3',action='store_true')
    args=parser.parse_args()
    with site(args.site) as address, tempfile.TemporaryDirectory() as temp, sync_playwright() as engine:
        browser=engine.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox','--disable-dev-shm-usage'])
        page=browser.new_page(viewport={'width':1320,'height':960})
        page.goto(address)
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        evidence={}
        for label,name in [('Chinese','前'*40),('Latin','W'*40)]:
            draft=json.loads((BASE/'examples/zero-total.json').read_text())
            draft['stations'][0]=name
            page.locator('#file').set_input_files(dict(name='long-station.json',mimeType='application/json',buffer=json.dumps(draft).encode()))
            page.wait_for_function('document.querySelector("#source").value.includes('+json.dumps(name)+')')
            with page.expect_download() as data: page.locator('#print').click()
            path=Path(temp)/'proof.svg'
            data.value.save_as(path)
            text=path.read_text()
            result=page.evaluate('''svg=>{
              const holder=document.createElement('div');holder.innerHTML=svg;document.body.append(holder);
              const root=holder.firstElementChild, width=root.viewBox.baseVal.width;
              const nodes=[...root.querySelectorAll('text')];
              const station=nodes.find(n=>n.textContent.includes('1 · '));
              const box=station.getBBox();
              const bar=root.querySelector('path[d*="h50"]');
              const m={width_mm:width,station_right_mm:box.x+box.width,station:station.textContent,calibration_mm:bar.getBBox().width};
              holder.remove();return m;
            }''',text)
            assert result['station'].endswith(name) and result['calibration_mm']==50,result
            if not args.baseline:assert result['station_right_mm'] < result['width_mm'],result
            evidence[label]=result
        if args.v3: check_notch(page,Path(temp),args.out,evidence)
        assert not errors,errors
        if args.out:args.out.mkdir(parents=True,exist_ok=True);(args.out/('v1-long-labels.json' if args.baseline else 'v3-operation.json' if args.v3 else 'v2-long-labels.json')).write_text(json.dumps(evidence,ensure_ascii=False,indent=2)+'\n')
        print(json.dumps(evidence,ensure_ascii=False));browser.close()

def check_notch(page,temp,out,evidence):
    source=BASE/'examples/ease-plan.json'
    page.locator('#file').set_input_files(source)
    page.wait_for_function('document.querySelector("#section").textContent==="Front → Shoulder"')
    page.locator('#notches summary').click()
    page.locator('#notchName').fill('Ease mark')
    page.locator('#notchArm').fill('25')
    page.locator('#notchEase').fill('45')
    submit=page.get_by_role('button',name='Place paired notch',exact=True)
    submit.click()
    assert 'inside' in page.locator('#notchResult').inner_text()
    assert page.locator('#rows tr').count()==2
    page.locator('#notchEase').fill('6')
    submit.click()
    message=page.locator('#notchResult').inner_text()
    assert '+6.00 mm' in message and '+2.00 mm' in message,message
    rows=page.locator('#rows tr').all_text_contents()
    assert len(rows)==3
    for i,expected in [(0,'+6.00'),(1,'+2.00'),(2,'−8.00')]:assert expected in rows[i]
    artifacts={}
    for id,filename in [('save','paired-notch.json'),('print','paired-notch.svg')]:
        with page.expect_download() as data:page.locator('#'+id).click()
        path=(out or temp)/filename
        data.value.save_as(path);artifacts[id]=path
    edited=json.loads(artifacts['save'].read_text())
    assert edited['stations']==['Front','Ease mark','Shoulder','Back']
    assert abs(edited['cap']['edges'][0]['to'][0]-31)<1e-6
    assert edited['arm']['edges'][0]['to']==[15,20]
    assert 'Ease mark' in artifacts['print'].read_text()
    if out:
        page.screenshot(path=out/'v3-desktop.png',full_page=True)
        page.set_viewport_size({'width':390,'height':844})
        assert page.evaluate('document.documentElement.scrollWidth===innerWidth')
        page.screenshot(path=out/'v3-narrow.png',full_page=True)
    page.locator('#preset').select_option(index=0)
    assert page.locator('#rows tr').count()==4
    page.locator('#file').set_input_files(artifacts['save'])
    page.wait_for_function("document.querySelector('#preset').selectedIndex===3")
    assert page.locator('#rows tr').all_text_contents()==rows
    evidence['paired_notch']={'input':source.name,'arm_offset_mm':25,'assigned_ease_mm':6,'split_ease_mm':[6,2],'front_cap_xy':edited['cap']['edges'][0]['to'],'front_arm_xy':edited['arm']['edges'][0]['to'],'invalid_then_recovered':True,'reopened_rows_equal':True,'operation_feedback':message}

if __name__=='__main__':main()
