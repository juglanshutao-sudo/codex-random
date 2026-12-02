"""Exercise the actual offline interface and record screenshots + CSV round trip."""
import csv
import functools
import io
import json
import math
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[1]
out=root/'evidence'
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(root)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
info={}
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
    page=browser.new_page(viewport={'width':1440,'height':1000},device_scale_factor=1,accept_downloads=True)
    errors=[];page.on('pageerror',lambda error:errors.append(str(error)))
    page.goto(url);page.wait_for_function("document.querySelector('#difference').textContent==='0.00'")
    page.screenshot(path=out/'desktop-match.png')
    assert page.locator('#chip0').evaluate('(e)=>e.style.background')==page.locator('#chip1').evaluate('(e)=>e.style.background')
    assert page.locator('#stateText').inner_text()=='数值匹配 ≤ 10⁻⁶'
    page.select_option('#target','99')
    page.locator('#mix').focus();page.keyboard.press('ArrowRight')
    assert page.locator('#difference').inner_text()=='0.00371'
    assert page.locator('#stateText').inner_text()=='数值有差异' and '#FEFEFE' in page.locator('#gamut').inner_text()
    page.screenshot(path=out/'tiny-difference.png')
    info['precision']={'target_percent':99,'percent_A':1,'delta_label':page.locator('#difference').inner_text(),'status':page.locator('#stateText').inner_text(),'srgb_per_sample':'#FEFEFE'}
    page.select_option('#target','48')
    page.locator('#day').click()
    original_paths=page.locator('#graph path').evaluate_all("(nodes)=>nodes.map(n=>n.getAttribute('d'))")
    page.locator('#bandMode').click()
    assert page.locator('#sumRef').inner_text()==page.locator('#sumView').inner_text()=='0.000'
    assert '抵消' in page.locator('#bandExplanation').inner_text()
    page.locator('#tung').click()
    assert page.locator('#difference').inner_text()=='25.18'
    page.locator('#spectrumMode').click()
    assert page.locator('#graph path').evaluate_all("(nodes)=>nodes.map(n=>n.getAttribute('d'))")==original_paths
    page.screenshot(path=out/'desktop.png')
    with page.expect_download() as dl:page.locator('#csv').click()
    dl.value.save_as(out/'demo-spectra.csv')
    records=list(csv.DictReader(io.StringIO((out/'demo-spectra.csv').read_text())))
    assert len(records)==471 and records[0]['wavelength_nm']=='360' and records[-1]['wavelength_nm']=='830'
    zs=[int(r['wavelength_nm']) for r in records]
    assert zs==list(range(360,831))
    denom=sum(float(r['SPD_view'])*float(r['y_bar']) for r in records)
    assert 'CC BY-SA 4.0' in records[0]['source_license']
    measured=[[100*sum(float(r['SPD_view'])*float(r[c])*float(r[s]) for r in records)/denom for c in ['x_bar','y_bar','z_bar']] for s in ['R_1','R_2']]
    ui=[[float(page.locator('#readout tr').nth(j).locator('td').nth(i).inner_text()) for j in range(3)] for i in range(2)]
    assert max(abs(a-b) for t,u in zip(measured,ui) for a,b in zip(t,u))<.0005
    page.locator('#bandMode').click()
    def numeric(text):
        return float(text.replace('−','-'))
    bounds=[(360,449),(450,499),(500,559),(560,619),(620,699),(700,830)]
    assert sum(high-low+1 for low,high in bounds)==471
    band_log={}
    for axis,cmf in zip('XYZ',['x_bar','y_bar','z_bar']):
        page.select_option('#axis',axis)
        results=[]
        for low,high in bounds:
            summands=[]
            for spd,helper in [('SPD_D65','ref'),('SPD_view','view')]:
                denominator=math.fsum(float(r[spd])*float(r['y_bar']) for r in records)
                subset=[r for r in records if low<=int(r['wavelength_nm'])<=high]
                terms=[100*(float(r['R_1'])-float(r['R_2']))*float(r[cmf])*float(r[spd])/denominator for r in subset]
                assert max(abs(float(r['d'+axis+'_'+helper])-term) for r,term in zip(subset,terms))<1e-12
                summands.append(math.fsum(terms))
            expected=[*summands,summands[1]-summands[0]]
            ui_values=[numeric(v) for v in page.locator('#bandRows tr').nth(len(results)).locator('td').all_text_contents()]
            assert max(abs(v-o) for v,o in zip(ui_values,expected))<.000501
            results.append({'band':[low,high],'reference':expected[0],'view':expected[1],'change':expected[2]})
        combined=math.fsum(row['change'] for row in results)
        assert abs(numeric(page.locator('#sumShift').inner_text())-combined)<.000501
        assert abs(combined-(measured[0]['XYZ'.index(axis)]-measured[1]['XYZ'.index(axis)]))<1e-9
        band_log[axis]={'bands':results,'sum':combined}
    page.select_option('#axis','X')
    assert '620–699' in page.locator('#bandExplanation').inner_text()
    page.evaluate('scrollTo(0,0)')
    page.screenshot(path=out/'desktop-contributions.png')
    with page.expect_download() as dl:page.locator('#save').click()
    dl.value.save_as(out/'demo-contributions.json')
    page.locator('#spectrumMode').click()
    page.select_option('#target','18')
    page.locator('#loadfile').set_input_files(out/'demo-contributions.json')
    page.wait_for_function("!document.querySelector('#bandView').hidden")
    assert page.locator('#axis').input_value()=='X' and page.locator('#target').input_value()=='48'
    assert page.locator('#difference').inner_text()=='25.18'
    page.locator('#spectrumMode').click()
    info['contributions']={'reflectance_curve_unchanged':True,'reopened_view':'bands/X','bands_checked':band_log}
    page.locator('#mix').focus();page.keyboard.press('Home');page.keyboard.press('ArrowRight')
    assert page.locator('#mix').input_value()=='1' and page.locator('#difference').inner_text()!='0.00'
    page.locator('#probe').focus();page.keyboard.press('ArrowRight')
    page.locator('#new').click()
    page.select_option('#ref','A');assert page.locator('#mix').input_value()=='100' and page.locator('#difference').inner_text()=='0.00'
    page.locator('#day').click();assert float(page.locator('#difference').inner_text())>3
    page.locator('#adapted').uncheck()
    with page.expect_download() as dl:page.locator('#save').click()
    dl.value.save_as(out/'demo-reopen.json')
    saved=json.loads((out/'demo-reopen.json').read_text())
    before=[page.locator(s).inner_text() for s in ['#difference','#variant','#readout','#probeValue','#gamut']]
    page.reload();page.wait_for_function("document.querySelector('#difference').textContent==='0.00'")
    page.locator('#loadfile').set_input_files(out/'demo-reopen.json');page.wait_for_function("document.querySelector('#notice').textContent.includes('恢复')")
    assert before==[page.locator(s).inner_text() for s in ['#difference','#variant','#readout','#probeValue','#gamut']]
    assert page.locator('#ref').input_value()=='A' and not page.locator('#adapted').is_checked()
    before_bad=page.locator('#readout').inner_text()
    for bad in ['broken json',json.dumps({**saved,'grid':'wrong-grid'}),json.dumps({**saved,'reflectance':[[-1]*471,[1]*471]}),json.dumps({**saved,'reflectance':[[.3]*471,[.3]*471]})]:
        page.locator('#loadfile').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':bad.encode()})
        page.wait_for_function("!document.querySelector('#loadfile').value && document.querySelector('#notice').textContent.includes('失败')")
        assert page.locator('#readout').inner_text()==before_bad
    page.select_option('#target','100');page.locator('#tung').click()
    assert page.locator('#difference').inner_text()=='0.00' and '裁剪' in page.locator('#gamut').inner_text()
    page.locator('#adapted').check();assert '均在' in page.locator('#gamut').inner_text()
    page.locator('summary').click();assert page.locator('a[href*="creativecommons"]').is_visible()
    info['desktop']={'viewport':[1440,1000],'chromium':browser.version,'csv_rows':len(records),'CSV_reintegrated_XYZ':measured,'reopened':saved['settings'],'negative_import_cases':4,'clipped_preview_exercised':True,'keyboard_mix_and_probe':True}
    mobile=browser.new_context(viewport={'width':390,'height':844},device_scale_factor=1,has_touch=True,is_mobile=True)
    p=mobile.new_page();p.on('pageerror',lambda error:errors.append(str(error)))
    p.goto(url);p.wait_for_function("document.querySelector('#difference').textContent==='0.00'")
    p.locator('#tung').tap();assert p.locator('#difference').inner_text()=='25.18'
    p.screenshot(path=out/'mobile.png')
    p.locator('#graph').scroll_into_view_if_needed();p.locator('#graph').tap(position={'x':120,'y':65})
    assert p.locator('#probeValue').inner_text()!='550 nm'
    p.locator('.plot').evaluate("n=>n.scrollIntoView({block:'start'})")
    assert p.locator('#graph').bounding_box()['y']>=0
    assert p.locator('#r1').bounding_box()['y']+p.locator('#r1').bounding_box()['height']<=844
    p.screenshot(path=out/'mobile-spectrum.png')
    p.locator('#bandMode').tap();p.select_option('#axis','Y')
    assert p.locator('#sumView').inner_text()=='−0.486'
    p.locator('.plot').evaluate("n=>n.scrollIntoView({block:'start'})")
    p.screenshot(path=out/'mobile-contributions.png')
    assert p.evaluate('document.documentElement.scrollWidth===innerWidth')
    info['mobile']={'viewport':[390,844],'touch_change_lamp':True,'touch_graph_probe':p.locator('#probeValue').inner_text(),'horizontal_overflow':False}
    assert not errors
    info['page_errors']=errors
    browser.close()
server.shutdown()
(out/'browser.json').write_text(json.dumps(info,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(info,ensure_ascii=False))
