"""Use local Chromium to exercise the ordinary interface and reopen its downloads."""
import argparse
import json
import io
from PIL import Image, ImageChops
from pathlib import Path
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from functools import partial
from threading import Thread
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument('--out',type=Path,default=None,help='Write PNGs, emitted files and observations to this directory')
args=parser.parse_args()
with TemporaryDirectory() as temp, sync_playwright() as p:
    out=args.out or Path(temp)
    out.mkdir(parents=True,exist_ok=True)
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=str(root)))
    Thread(target=server.serve_forever,daemon=True).start()
    addr='http://127.0.0.1:'+str(server.server_port)
    browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1366,'height':944},device_scale_factor=1,accept_downloads=True)
    errors=[]
    page.on('pageerror',lambda exc: errors.append(str(exc)))
    page.goto(addr+'/index.html')
    def click(id): page.locator('#'+id).click()
    def download(locator,file):
        with page.expect_download() as info: locator.click()
        info.value.save_as(str(out/file))
    assert page.title().startswith('交错印痕')
    page.locator('#title').fill('折潮 · 试印')
    click('pull')
    first=page.locator('.proof').first
    for plate in [-1,0,1,2]:
        first.locator('select').select_option(str(plate))
        filename='fold-tide.svg' if plate==-1 else f'ink-{plate+1}.svg'
        download(first.get_by_text('导出 SVG'),filename)
        svg=ET.parse(out/filename).getroot()
        layers=[g for g in svg if g.get('{http://www.inkscape.org/namespaces/inkscape}groupmode')=='layer']
        assert len(layers)==(3 if plate==-1 else 1),len(layers)
    first.locator('select').select_option('-1')
    page.locator('#next').click()
    mark=page.locator('#scanvalue').inner_text()
    page.get_by_role('button',name='林间孔雀').click()
    page.locator('#title').fill('折潮 · 林版')
    click('pull')
    page.screenshot(path=out/'desktop.png',full_page=True)
    download(page.locator('#save'),'studio.json')
    original=json.loads((out/'studio.json').read_text())
    assert len(original['proofs'])==2
    click('reroll')
    page.locator('#file').set_input_files(str(out/'studio.json'))
    page.wait_for_function("document.querySelector('#title').value==='折潮 · 林版'")
    assert page.locator('#scanvalue').inner_text()==mark
    click('compare')
    left=page.locator('#left-proof')
    right=page.locator('#right-proof')
    left.select_option('1')
    assert right.input_value()=='0'
    right.select_option('1')
    assert left.input_value()=='0'
    # Compare actual pixels at matching page coordinates across three wipe settings.
    wipe=page.locator('#wipe')
    wipe.focus()
    plates={}
    for key in ['Home','End']:
        page.keyboard.press(key)
        plates[key]=Image.open(io.BytesIO(page.locator('#overlay-paper').screenshot())).convert('RGB')
    wipe.press('Home')
    for _ in range(5):wipe.press('PageUp')
    assert wipe.input_value()=='50'
    combined=Image.open(io.BytesIO(page.locator('#overlay-paper').screenshot())).convert('RGB')
    width,height=combined.size
    fidelity={}
    for key,area in [('End',(5,4,width//2-5,height-4)),('Home',(width//2+5,4,width-5,height-4))]:
        dif=ImageChops.difference(combined.crop(area),plates[key].crop(area))
        hist=dif.histogram()
        channels=dif.width*dif.height*3
        fidelity[key]={'max_delta':max(r[1] for r in dif.getextrema()),'mean_channel_delta':sum((i%256)*v for i,v in enumerate(hist))/channels,'fraction_over_8':sum(v for i,v in enumerate(hist) if i%256>8)/channels}
        assert fidelity[key]['mean_channel_delta']<1 and fidelity[key]['fraction_over_8']<.01,fidelity
    assert ImageChops.difference(plates['Home'],plates['End']).getbbox()
    page.screenshot(path=out/'compare-desktop.png')
    page.get_by_role('checkbox',name='借用右版墨 2').uncheck()
    click('remix')
    assert page.locator('#title').input_value().endswith('借墨')
    click('pull')
    download(page.locator('#save'),'remixed-studio.json')
    remix=json.loads((out/'remixed-studio.json').read_text())
    assert remix['proofs'][:2]==original['proofs'] and len(remix['proofs'])==3
    base,donor=original['proofs']
    assert remix['work']['lines']==base['lines'] and remix['work']['scan']==base['scan']
    assert remix['work']['inks']==[donor['inks'][0],base['inks'][1],donor['inks'][2]]
    third=page.locator('.proof').nth(2)
    download(third.get_by_text('导出 SVG'),'remixed.svg')
    page.locator('#file').set_input_files(str(out/'remixed-studio.json'))
    page.wait_for_function("document.querySelector('#status').textContent.includes('架上 3 张')")
    first.get_by_text('重开').click()
    assert page.locator('#title').input_value()=='折潮 · 试印'
    original_title=page.locator('#title').input_value()
    page.locator('#file').set_input_files({'name':'broken.json','mimeType':'application/json','buffer':b'{"format":false}'})
    page.get_by_role('status').get_by_text('打开失败',exact=False).wait_for()
    assert page.locator('#title').input_value()==original_title
    click('edit')
    page.locator('#endpoints').fill('0, 100\n0, 100')
    page.get_by_text('应用线束').click()
    assert '重合' in page.locator('#editerror').inner_text()
    page.locator('#endpoints').fill('10,90\n50,50\n90,10')
    page.get_by_text('应用线束').click()
    page.locator('#scan').focus()
    page.keyboard.press('Home')
    click('next')
    assert '3 对' in page.locator('#crossings').inner_text() and 'C › B › A' in page.locator('#order').inner_text()
    page.locator('#scan').focus()
    page.keyboard.press('End')
    assert page.locator('#next').is_disabled()
    click('play')
    page.wait_for_function("Number(document.querySelector('#scan').value)>120 && Number(document.querySelector('#scan').value)<5000")
    click('play')
    output_server=ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=str(out)))
    Thread(target=output_server.serve_forever,daemon=True).start()
    page.goto('http://127.0.0.1:'+str(output_server.server_port)+'/fold-tide.svg')
    assert page.locator('svg').count()==1
    page.screenshot(path=out/'reopened-print.png')
    mobile=browser.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,device_scale_factor=1,accept_downloads=True)
    mobile.goto(addr+'/index.html')
    mobile.locator('#motif').select_option('1')
    box=mobile.locator('#sheet').bounding_box()
    mobile.touchscreen.tap(box['x']+box['width']*.67,box['y']+box['height']*.5)
    mobile.locator('#next').tap()
    mobile.locator('#pull').tap()
    mobile.locator('#sheet').scroll_into_view_if_needed()
    mobile.evaluate('window.scrollTo(0,0)')
    mobile.screenshot(path=out/'mobile.png',full_page=True)
    assert mobile.evaluate('document.documentElement.scrollWidth===innerWidth')
    with mobile.expect_download() as saved: mobile.locator('#save').tap()
    saved.value.save_as(str(out/'mobile-studio.json'))
    mobile.locator('#file').set_input_files(str(out/'mobile-studio.json'))
    mobile.wait_for_function("document.querySelector('#status').textContent.includes('已打开')")
    assert mobile.locator('.proof').count()==1
    mobile.get_by_role('button',name='紫铜暮色').tap()
    mobile.locator('#pull').tap()
    mobile.locator('#compare').tap()
    mobile.locator('#overlay-paper').tap(position={'x':76,'y':54})
    assert 10<int(mobile.locator('#wipe').input_value())<40
    mobile.screenshot(path=out/'compare-mobile.png')
    mobile.get_by_role('checkbox',name='借用右版墨 1').uncheck()
    mobile.locator('#remix').tap()
    mobile.locator('#pull').tap()
    with mobile.expect_download() as saved:mobile.locator('#save').tap()
    saved.value.save_as(str(out/'mobile-remixed.json'))
    mobile.locator('#reroll').tap()
    mobile.locator('#file').set_input_files(str(out/'mobile-remixed.json'))
    mobile.wait_for_function("document.querySelector('#status').textContent.includes('架上 3 张')")
    mobile_saved=json.loads((out/'mobile-remixed.json').read_text())
    assert mobile_saved['work']['inks'][0]==mobile_saved['proofs'][0]['inks'][0]
    mobile_proof=mobile.locator('.proof').last
    mobile_proof.locator('select').select_option('1')
    with mobile.expect_download() as actual:mobile_proof.get_by_text('导出 SVG').tap()
    actual.value.save_as(str(out/'mobile-remixed-plate2.svg'))
    reopened=browser.new_page()
    for file in ['mobile-remixed-plate2.svg','remixed.svg']:
        reopened.goto('http://127.0.0.1:'+str(output_server.server_port)+'/'+file)
        assert reopened.locator('svg').count()==1 and not reopened.locator('[data-live-guide]').count()
    print(json.dumps({'browser':browser.version,'desktop':'1366×944','mobile':'390×844','paper':'reopened SVG as a browser document','ink_layers_checked':[3,1,1,1],'saved_proofs':2,'next_event':mark,'mobile_remixed_proofs':3,'desktop_remixed_proofs':3,'registered_wipe_pixel_deltas':fidelity,'borrowed_inks_desktop':[1,3],'borrowed_inks_mobile':[2,3],'bad_file':'rejected and current work retained','triple':'A×B, A×C, B×C at 1/2','javascript_errors':errors},ensure_ascii=False,indent=2))
    assert not errors,errors
    browser.close()
