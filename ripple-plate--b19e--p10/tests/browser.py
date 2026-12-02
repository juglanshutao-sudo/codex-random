"""Browser QA. python tests/browser.py [destination] with Playwright + Chromium + Pillow."""
from pathlib import Path
import json
import os
import shutil
import sys
import tempfile
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from math import cos, hypot, pi
from PIL import Image, ImageChops, ImageOps
from io import BytesIO
from zipfile import ZipFile
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
OUT=Path(sys.argv[1]) if len(sys.argv)>1 else Path(tempfile.mkdtemp(prefix="ripple-"))
OUT.mkdir(parents=True,exist_ok=True)

def slider(page, name, key):
    el=page.locator("#"+name)
    el.focus()
    el.press(key)

def file_download(page, button, name):
    with page.expect_download() as event:
        page.locator("#"+button).click()
    path=OUT/name
    event.value.save_as(path)
    return path

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args): pass

@contextmanager
def serve():
    server=ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=ROOT))
    thread=Thread(target=server.serve_forever,daemon=True)
    thread.start()
    try: yield f"http://127.0.0.1:{server.server_port}/index.html"
    finally: server.shutdown();server.server_close();thread.join()

with serve() as url, sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ.get("CHROMIUM") or shutil.which("chromium"),args=["--no-sandbox"])
    desktop=browser.new_context(viewport={"width":1280,"height":900},reduced_motion="reduce")
    errors=[]
    page=desktop.new_page()
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(url)
    page.wait_for_function("document.querySelector('#frame').textContent === '042°'")
    desktop.set_offline(True)
    pin=page.locator(".pin").nth(1)
    bbox=pin.bounding_box()
    page.mouse.move(bbox["x"]+20,bbox["y"]+20);page.mouse.down()
    page.mouse.move(bbox["x"]+43,bbox["y"]+14,steps=3);page.mouse.up()
    assert float(page.locator("#x").input_value())>98
    pin.press("ArrowLeft")
    slider(page,"phase","ArrowRight")
    assert page.locator("#phase-value").inner_text()=="66°"
    page.locator("#play").click()
    page.wait_for_function("document.querySelector('#frame').textContent !== '042°'")
    page.locator("#play").click()
    page.get_by_role("button",name="Tidal fold").click()
    # Deterministic operated screenshot and sample export: edit an exact phase.
    page.get_by_role("button",name="Edit Source B").click()
    slider(page,"phase","ArrowRight")
    page.locator("#handles").click()
    page.locator("#save").click()
    recipe_path=file_download(page,"download","operated.ripple.json")
    original=json.loads(recipe_path.read_text())
    assert original["sources"][1]["phase"]==66 and original["angle"]==42
    png=file_download(page,"export","operated.png")
    with Image.open(png) as im:
        assert im.size==(1800,1200)
        # Independently evaluate well-inside ink and paper pixels.
        n=0
        for i in range(0,1800,53):
            for j in range(0,1200,83):
                x=(i+.5)/12;y=(j+.5)/12
                z=sum(cos(2*pi*hypot(x-s["x"],y-s["y"])/original["wavelength"] +
                      (s["phase"]-original["angle"])*pi/180) for s in original["sources"])/len(original["sources"])
                expected=None
                if abs(z)>.66: expected=(34,49,77) if z>0 else (206,74,44)
                if abs(z)<.10: expected=(249,234,205)
                if expected:
                    assert im.getpixel((i,j))[:3]==expected
                    n+=1
        assert n>100
    page.locator('#film').select_option('crest')
    page.wait_for_function("""() => { const c=document.querySelector('#field'), d=c.getContext('2d').getImageData(0,0,150,100).data;
      return d.every((v,i)=>i%4!==0 || v===d[i+1] && v===d[i+2]); }""")
    page.screenshot(path=OUT/'crest-film.png',full_page=True)
    zipped=file_download(page,'films','registered-films.zip')
    with ZipFile(zipped) as z:
        assert z.testzip() is None and set(z.namelist())=={'crest.png','trough.png','plate.ripple.json'}
        assert json.loads(z.read('plate.ripple.json')) == original
        paper=Image.new('RGB',(1800,1200),(249,234,205))
        masks=[]
        for name,rgb in [('crest',(34,49,77)),('trough',(206,74,44))]:
            with Image.open(BytesIO(z.read(name+'.png'))) as film:
                assert film.size==(1800,1200)
                chan=film.convert('RGB').split()
                assert ImageChops.difference(chan[0],chan[1]).getbbox() is None
                assert ImageChops.difference(chan[1],chan[2]).getbbox() is None
                mask=ImageOps.invert(chan[0])
                assert mask.getextrema()==(0,255)
                masks.append(mask)
                paper=Image.composite(Image.new('RGB',paper.size,rgb),paper,mask)
        assert ImageChops.darker(*masks).getbbox() is None
        with Image.open(png) as actual:
            diff=ImageChops.difference(paper,actual.convert('RGB'))
            max_error=max(b for _,b in diff.getextrema())
            assert max_error <= 1
    page.locator('#film').select_option('composite')
    desktop.set_offline(False);page.reload();desktop.set_offline(True);page.get_by_role("button",name="Reopen shelf recipe").click()
    page.get_by_role("button",name="Edit Source B").click()
    assert page.locator("#phase-value").inner_text()=="66°"
    page.get_by_role("button",name="Night choir").click()
    page.locator("#file").set_input_files(recipe_path)
    page.wait_for_function("document.querySelector('#status').textContent.startsWith('Opened ')")
    page.get_by_role("button",name="Edit Source B").click()
    assert page.locator("#phase-value").inner_text()=="66°"
    page.locator("#file").set_input_files({"name":"bad.json","mimeType":"application/json","buffer":b'{"version":0}'})
    page.wait_for_function("document.querySelector('#status').textContent.startsWith('Could not open')")
    assert page.locator("#phase-value").inner_text()=="66°"
    page.locator("#save").click()
    page.locator("#title").click()
    page.screenshot(path=OUT/"desktop.png",full_page=True)
    assert page.evaluate("document.documentElement.scrollWidth === innerWidth")
    fractional={**original,"wavelength":17.6,"sources":[{"x":43.25,"y":20.056,"phase":13.7}]}
    def upload(data):
        page.locator("#file").set_input_files({"name":"probe.json","mimeType":'application/json',"buffer":json.dumps(data).encode()})
    upload(fractional)
    page.wait_for_function("document.querySelector('#wave-value').textContent === '17.6 u'")
    assert float(page.locator('#phase').input_value()) == 13.7
    assert float(page.locator('#wavelength').input_value()) == 17.6
    page.locator('#x').fill('80');page.locator('#x').press('Tab')
    assert page.locator('#y').input_value() == '20.056'
    upload({**fractional,"ink":["moss"]})
    page.wait_for_function("document.querySelector('#status').textContent.startsWith('Could not open')")
    saved=json.loads(file_download(page,'download','precision.ripple.json').read_text())
    assert saved == {**fractional,"sources":[{**fractional["sources"][0],"x":80}]}
    mobile=browser.new_context(viewport={"width":390,"height":844},is_mobile=True,has_touch=True,device_scale_factor=1,reduced_motion="reduce")
    tab=mobile.new_page();tab.on("pageerror",lambda error: errors.append(str(error)))
    tab.goto(url);mobile.set_offline(True)
    tab.get_by_role("button",name="Counterpoint").tap()
    tab.get_by_role("button",name="Add source").tap()
    tab.locator("#x").fill("71");tab.locator("#x").press("Tab")
    tab.locator("#y").fill("32");tab.locator("#y").press("Tab")
    slider(tab,"wavelength","ArrowLeft")
    tab.locator("#save").tap()
    tab.locator('#phase').scroll_into_view_if_needed()
    tab.evaluate("document.querySelector('#phase').scrollIntoView({block:'center'})")
    preview=tab.locator('.mobile-proof').bounding_box()
    assert 0 <= preview['y'] and preview['y']+preview['height'] < 844
    before=tab.locator('#mini').evaluate("c=>c.toDataURL()")
    slider(tab,'phase','ArrowRight')
    tab.wait_for_function("before=>document.querySelector('#mini').toDataURL() !== before",arg=before)
    tab.screenshot(path=OUT/'mobile-detail.png')
    tab.locator('.mobile-proof').tap()
    assert 0 <= tab.locator('#field').bounding_box()['y'] < 200
    assert tab.locator("#count").inner_text()=="3 / 5" and tab.locator("#wave-value").inner_text()=="22 u"
    tab.wait_for_timeout(400)  # Let the native touch highlight clear.
    tab.evaluate("window.scrollTo(0,0)");tab.screenshot(path=OUT/"mobile.png",full_page=True)
    assert tab.evaluate("document.documentElement.scrollWidth === innerWidth")
    assert not errors, errors
    print(f"PASS Chromium {browser.version}. Desktop drag, keyboard, live/freeze, PNG ({n} independent pixels), JSON round trip, shelf reload, invalid recipe preservation. ZIP checksums and three members, grayscale films, nonoverlap, 2,160,000 recomposed pixels (max channel error {max_error}). Fractional slider, single-axis precision, typed ink rejection. Mobile touch, live sticky proof, return link, X/Y, wavelength, no overflow. Artifacts: {OUT}")
    browser.close()
