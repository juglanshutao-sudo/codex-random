"""Run against a local static server. Use --out for a fresh evidence directory."""
import argparse, json, math, shutil, tempfile
import fitz
from pathlib import Path
from playwright.sync_api import sync_playwright

args=argparse.ArgumentParser()
args.add_argument('--url',default='http://127.0.0.1:8811')
args.add_argument('--out',type=Path,default=Path(tempfile.mkdtemp(prefix='kiku-check-')))
p=args.parse_args(); p.out.mkdir(exist_ok=True, parents=True)
root=Path(__file__).resolve().parents[1]
with sync_playwright() as api:
    browser=api.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox','--disable-dev-shm-usage'])
    ctx=browser.new_context(viewport={'width':1350,'height':960},accept_downloads=True)
    page=ctx.new_page()
    errors=[]
    page.on('pageerror',lambda err: errors.append(str(err)))
    page.goto(p.url);page.locator('#nameDisplay').get_by_text('朱砂八瓣').wait_for()
    page.evaluate('document.fonts.ready');page.screenshot(path=p.out/'desktop.png',full_page=True)
    assert page.locator('#stepOut').inner_text()=='128 / 128'
    page.locator('#edit').click()
    # Capture two actual pin centers from the known pole projection. Send pointer events through Chromium.
    rect=page.locator('#globe').bounding_box()
    r=min(rect['width']*.41,rect['height']*.435)
    cx=rect['x']+rect['width']/2;cy=rect['y']+rect['height']*.475
    yaw=-.69
    def near(f):
        t=math.sin(f*math.pi/2); return (cx-r*math.sin(yaw)*t,cy+r*math.cos(yaw)*t)
    page.mouse.move(*near(.072));page.mouse.down();page.mouse.move(*near(.19),steps=6);page.mouse.up()
    assert float(page.locator('#near').input_value())>15
    page.locator('#undo').click();assert page.locator('#near').input_value()=='7.2'
    page.locator('#redo').click();assert float(page.locator('#near').input_value())>15
    page.locator('#color').fill('#3ba99e');page.locator('#color').dispatch_event('change')
    page.locator('#down').click();assert page.locator('#rows button').first.inner_text().startswith('B')
    page.locator('#prev').click();assert page.locator('#stepOut').inner_text()=='127 / 128'
    page.locator('#circ').fill('300');page.locator('#circ').press('Enter');assert '75 mm' in page.locator('#crowd').inner_text()
    page.locator('#rotate').click();page.locator('#globe').focus();page.keyboard.press('ArrowDown');page.keyboard.press('ArrowRight')
    with page.expect_download() as ev:page.locator('#save').click()
    ev.value.save_as(p.out/'edited.kiku.json')
    saved=json.loads((p.out/'edited.kiku.json').read_text())
    assert saved['rows'][1]['color']=='#3ba99e' and saved['circumference']==300
    page.reload();assert page.locator('#circ').input_value()=='300'
    page.locator('#file').set_input_files(str(root/'examples/cinnabar.kiku.json'))
    page.wait_for_function("document.getElementById('circ').value==='240'")
    page.locator('#file').set_input_files({'name':'broken.json','mimeType':'application/json','buffer':b'{"format":"wrong"}'})
    page.wait_for_function("document.getElementById('status').textContent.includes('打开失败')")
    assert page.locator('#circ').input_value()=='240'
    with page.expect_download() as ev:page.locator('#pdf').click()
    ev.value.save_as(p.out/'runtime-atlas.pdf')
    actual_pdf=p.out/'runtime-atlas.pdf'; sample_pdf=root/'examples/cinnabar-atlas.pdf'
    pdf_bytes_match=actual_pdf.read_bytes()==sample_pdf.read_bytes()
    # The embedded title bitmap uses the exporting device's font. Check diagrams and print text across platforms.
    with fitz.open(actual_pdf) as actual,fitz.open(sample_pdf) as sample:
        assert len(actual)==len(sample)
        for a,b in zip(actual,sample):
            assert a.rect==b.rect and a.get_text()==b.get_text() and a.get_drawings()==b.get_drawings()
    page.locator('#file').set_input_files(str(p.out/'edited.kiku.json'))
    page.wait_for_function("document.getElementById('circ').value==='300'")
    page.locator('#edit').click();page.locator('#step').focus();page.keyboard.press('Home')
    for i in range(13):page.keyboard.press('ArrowRight')
    assert page.locator('#stepOut').inner_text()=='13 / 128'
    page.screenshot(path=p.out/'editing.png',full_page=True)
    # A two-round color fixture isolates the actual over/under change in the live canvas.
    fixture=json.loads((root/'examples/cinnabar.kiku.json').read_text())
    fixture['rows']=fixture['rows'][:2];fixture['rows'][0]['color']='#e32931';fixture['rows'][1]['color']='#286bf3'
    fixture['thread']=1.7
    page.locator('#file').set_input_files({'name':'overlap.json','mimeType':'application/json','buffer':json.dumps(fixture).encode()})
    page.wait_for_function("document.getElementById('stepOut').textContent==='16 / 16'")
    page.locator('#pole').click();page.locator('#rotate').click()
    page.evaluate("""() => {const c=document.querySelector('canvas');window.oldFrame=c.getContext('2d').getImageData(0,0,c.width,c.height).data;}""")
    page.locator('#down').click()
    overlap=page.evaluate("""() => {
      const c=document.querySelector('canvas'),b=c.getContext('2d').getImageData(0,0,c.width,c.height).data,a=window.oldFrame;
      let count=0,example=null;
      for(let i=0;i<a.length;i+=4)if(a[i+2]>a[i]+100 && b[i]>b[i+2]+100){
        count++; example={x:(i/4)%c.width,y:Math.floor(i/4/c.width),before:[...a.slice(i,i+3)],after:[...b.slice(i,i+3)]};
      }
      return {colorFlips:count,example};
    }""")
    assert overlap['colorFlips']>12,overlap
    mobile=browser.new_context(viewport={'width':390,'height':844},device_scale_factor=1,is_mobile=True,has_touch=True)
    phone=mobile.new_page();phone.on('pageerror',lambda e:errors.append(str(e)));phone.goto(p.url)
    phone.locator('#nameDisplay').get_by_text('朱砂八瓣').wait_for();phone.locator('#side').tap()
    b=phone.locator('#globe').bounding_box();mx=b['x']+b['width']*.55;my=b['y']+b['height']*.54
    client=mobile.new_cdp_session(phone)
    for kind,points in [('touchStart',[{'x':mx,'y':my}]),('touchMove',[{'x':mx+60,'y':my-65}]),('touchEnd',[])]:
        client.send('Input.dispatchTouchEvent',{'type':kind,'touchPoints':points})
    assert phone.evaluate('document.documentElement.scrollWidth===innerWidth')
    phone.screenshot(path=p.out/'mobile.png',full_page=True)
    assert not errors,errors
    print(json.dumps({'browser':browser.version,'desktop':[1350,960],'mobile':[390,844],'restoredCircumference':300,'selectedStep':13,'redoNearPct':float(saved['anchors']['A']['near'])*100,'rounds':len(saved['rows']),'mobileOverflow':False,'pageErrors':errors,'pdfByteMatch':pdf_bytes_match,'pdfPrintContentMatch':True,'crossings':overlap},indent=2))
    browser.close()
