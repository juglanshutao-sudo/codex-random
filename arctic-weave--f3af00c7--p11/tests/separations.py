"""Exercise the download UI, then rasterize the downloaded plates independently in Chromium."""
import base64
import json
import sys
import tempfile
from pathlib import Path
from io import BytesIO
from urllib.parse import urlencode
import xml.etree.ElementTree as ET
from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright

base = sys.argv[1] if len(sys.argv)>1 else 'http://127.0.0.1:43111'
def download(page, folder):
    with page.expect_download() as event:
        page.locator('#export').click()
    d = event.value
    path = Path(folder) / d.suggested_filename
    d.save_as(path)
    return path.name, path.read_bytes()

def pix(page, layers):
    tags = ''.join('<img src="data:image/svg+xml;base64,' + base64.b64encode(svg).decode() + '">' for svg in layers)
    page.set_content('<style>*{margin:0}body{background:#fcf8ec}img{position:absolute;width:480px;height:480px}</style>'+tags)
    page.evaluate('Promise.all([...document.images].map(i=>i.decode()))')
    return Image.open(BytesIO(page.screenshot(clip={'x':0,'y':0,'width':480,'height':480}))).convert('RGB')

with tempfile.TemporaryDirectory() as folder, sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page = browser.new_page()
    page.goto(base+'/index.html')
    page.locator('#seed').fill('test draft')
    page.locator('#forward').click()
    page.locator('#palette').select_option('lichen')
    assert page.locator('#seed').input_value() == 'test draft'
    url = base+'/index.html#order=2&phase=cut&palette=lichen&seed=other&layer=all&color=dir'
    page.goto(url)
    page.wait_for_function("document.querySelector('#counter').value === '02'")
    assert page.locator('#seed').input_value()=='other'
    same_tab = page.locator('#art').inner_html()
    page.reload()
    assert same_tab==page.locator('#art').inner_html()
    view=browser.new_page()
    print('Unapplied draft survived order and palette changes. Same-tab order 2 cut matches hard reload.')
    names=set()
    for basis in ['dir','age']:
        args={'order':31,'phase':'fill','palette':'indigo','seed':'霜 & 星','layer':'all','color':basis}
        page.goto(base+'/index.html#'+urlencode(args))
        page.wait_for_function("(basis)=>document.querySelector('#color').value===basis && document.querySelector('#counter').value==='31'",arg=basis)
        _,proof=download(page,folder)
        plates=[]
        for i in range(4):
            page.locator('#swatches button').nth(i+1).click()
            name,svg=download(page,folder)
            assert name not in names
            names.add(name)
            doc=ET.fromstring(svg)
            assert json.loads(doc.find('{*}metadata').text)['seed']=='霜 & 星'
            assert not doc.findall('{*}rect') and len(doc.findall('{*}g'))==1
            plates.append(svg)
        combined=pix(view,[proof]); stack=pix(view,plates)
        difference=ImageChops.difference(combined,stack)
        peak=max(x[1] for x in difference.getextrema())
        # Separate RGBA surfaces undergo intermediate 8-bit rounding at antialiased edges.
        print(f'{basis} four independently rendered files: max RGB channel error {peak}/255; file names distinct')
        assert peak<=3, difference.getbbox()
        assert pix(view,[plates[-1]]).tobytes()!=stack.tobytes()
    browser.close()
