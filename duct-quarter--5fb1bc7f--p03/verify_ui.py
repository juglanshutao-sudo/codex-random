"""Optional Playwright browser inspection. Starts a temporary local-only server."""
import csv
import io
import json
import os
import subprocess
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

def inspect(url, evidence):
    evidence.mkdir(parents=True,exist_ok=True)
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),
                                   args=['--no-sandbox','--disable-dev-shm-usage'])
        p=browser.new_page(viewport={'width':1280,'height':860},device_scale_factor=1)
        p.goto(url)
        p.get_by_text('已计算 · 可保存此次条件与曲线').wait_for()
        assert p.locator('#reflection').inner_text()=='0%'
        p.screenshot(path=evidence/'desktop.png')
        p.locator('#outlet_cm2').fill('16')
        p.locator('#length_pct').fill('10')
        p.locator('#area_pct').fill('10')
        p.get_by_text('计算反射谱').click()
        p.get_by_text('设计点超限',exact=True).wait_for()
        assert p.locator('#reflection').inner_text()=='8.669%'
        with p.expect_download() as f: p.locator('#save').click()
        config=Path(f.value.path()).read_bytes()
        assert json.loads(config)['outlet_cm2']==16
        with p.expect_download() as f: p.locator('#csv').click()
        rows=list(csv.DictReader(io.StringIO(Path(f.value.path()).read_text())))
        assert len(rows)==361 and abs(float(rows[180]['geometric_R_power'])-.08669298484611215)<1e-14
        p.reload()
        p.get_by_text('已计算 · 可保存此次条件与曲线').wait_for()
        p.locator('#open').set_input_files({'name':'reload.json','mimeType':'application/json','buffer':config})
        p.get_by_text('设计点超限',exact=True).wait_for()
        p.locator('#open').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':b'{}'})
        p.get_by_text('读取失败',exact=False).wait_for()
        assert p.locator('#reflection').inner_text()=='8.669%'
        p.locator('#inlet_cm2').fill('-1')
        p.get_by_text('计算反射谱').click()
        assert not p.locator('#inlet_cm2').evaluate('(el)=>el.validity.valid')
        p.locator('#open').set_input_files({'name':'reload.json','mimeType':'application/json','buffer':config})
        p.get_by_text('已计算 · 可保存此次条件与曲线').wait_for()
        p.set_viewport_size({'width':390,'height':844})
        p.wait_for_function("document.querySelector('#plot svg').viewBox.baseVal.width < 400")
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
        p.screenshot(path=evidence/'mobile.png',full_page=True)
        print('Chromium',browser.version,'desktop 1280x860; mobile 390x844 full-page')
        print('Nominal → ratio 16, length +10%, area +10% → reflection 8.669%, design point excluded')
        print('Downloaded JSON re-opened after reload; CSV: 361 rows, f0 checked; invalid JSON schema and numeric input rejected')
        p.set_viewport_size({'width':1280,'height':860})
        for inlet,outlet,direction in [(1,3,'出口扩张'),(3,1,'出口收缩'),(1,1,'两端等截面')]:
            condition=dict(json.loads(config),inlet_cm2=inlet,outlet_cm2=outlet,
                           area_pct=0,length_pct=0,threshold_pct=25,density_kg_m3=12)
            p.locator('#open').set_input_files({'name':'direction.json','mimeType':'application/json','buffer':json.dumps(condition).encode()})
            p.wait_for_function("([i,o])=>Number(document.querySelector('#inlet_cm2').value)===i && Number(document.querySelector('#outlet_cm2').value)===o",arg=[inlet,outlet])
            label=p.locator('#duct').get_attribute('aria-label')
            assert direction in label
            wall=p.locator('#wall').get_attribute('d')
            import re
            half=[abs(30-float(x)) for x in re.search(r'M2 ([\d.e+\-]+) H65 V([\d.e+\-]+) H148 V([\d.e+\-]+)',wall).groups()]
            assert abs((half[-1]/half[0])**2-outlet/inlet)<1e-12
            assert abs((half[1]/half[0])**2-(outlet/inlet)**.5)<1e-12
            direct=p.locator('#rows tr').last.inner_text()
            assert '≥ 1,800' in direct
            if inlet==3:p.screenshot(path=evidence/'contraction.png')
            print(label,direct)
        off=dict(json.loads(config),area_pct=0)
        p.locator('#open').set_input_files({'name':'off-design.json','mimeType':'application/json','buffer':json.dumps(off).encode()})
        p.get_by_text('设计点超限',exact=True).wait_for()
        row=p.locator('#optima tr').first.inner_text()
        assert '909.09' in row and '838.1–980.08' in row
        assert '全窗' in p.locator('#optima tr').last.inner_text()
        p.screenshot(path=evidence/'off-design.png',full_page=True)
        p.set_viewport_size({'width':390,'height':844})
        p.wait_for_function("document.querySelector('#plot svg').viewBox.baseVal.width < 400")
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
        p.screenshot(path=evidence/'off-design-mobile.png',full_page=True)
        print('V3 design-point exclusion + off-design optimum and threshold interval:',row)
        browser.close()

if __name__=='__main__':
    server=subprocess.Popen([sys.executable,'-B','serve.py','--port','0'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True)
    try:
        url=server.stdout.readline().strip()
        if not url: raise RuntimeError('本机实验服务无法启动')
        inspect(url,Path(sys.argv[1]) if len(sys.argv)>1 else Path("evidence/v3"))
    finally:
        server.terminate()
        server.wait()
