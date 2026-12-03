"""Verify print order/handedness independently, all original poses, and actual UI."""
import argparse
from io import BytesIO
from PIL import Image, ImageChops, ImageStat, ImageOps
from pypdf import PdfReader
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
import math
import re
import shutil
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
NS={'s':'http://www.w3.org/2000/svg'}
SVG='{'+NS['s']+'}'

def angle(node):
    return float(re.fullmatch(r'rotate\(([-.\d]+)\)',node.get('transform')).group(1))

def serialized_children(node):
    return ''.join(ET.tostring(c,encoding='unicode') for c in node)

def verify_exports():
    contact=ET.parse(ROOT/'editions/contact.svg').getroot().findall('s:g/s:svg',NS)
    assert len(contact)==36
    for c in range(3):
        sheet=ET.parse(ROOT/f'editions/plate-{c+1}.svg').getroot()
        assert [sheet.get(v) for v in ('width','height','viewBox')]==['210mm','297mm','0 0 210 297']
        physical=sheet.find(".//s:g[@id='physical-disc']",NS)
        assert physical.get('transform')=='translate(105 137)'
        assert any(float(n.get('r'))==90 for n in physical.findall('s:circle',NS))
        assert any(float(n.get('r'))==1.4 for n in physical.findall('s:circle',NS))
        seats=physical.findall("s:g[@class='sector']",NS)
        slots=physical.findall("s:g[@class='slit']",NS)
        assert len(seats)==len(slots)==12
        expected=[serialized_children(n) for n in contact[c*12:c*12+12]]
        assert len(set(expected))==12
        observations=[]
        for step in range(13):
            # Rotate the physical center of each picture/slit using its actual print transform.
            def distance(item):
                theta=math.radians(angle(item)+step*30)
                return math.hypot(65*math.sin(theta),65*(1-math.cos(theta)))
            nearest=min(seats,key=distance)
            slit=min(slots,key=distance)
            assert distance(nearest)<1e-10 and distance(slit)<1e-10
            assert slit[0].get('d')=='M-.65 -90.05H.65V-81.7H-.65Z'
            mirror=nearest.find("s:g[@class='mirror-art']",NS)
            assert mirror.get('transform')=='scale(-1 1)'
            tile=mirror.find('s:svg',NS)
            x,y,w,h=[float(tile.get(k)) for k in ('x','y','width','height')]
            assert math.isclose(x+w/2,0) and math.isclose(y+h/2,-65)
            assert tile.get('viewBox')=='0 0 160 148' and math.isclose(w/160,h/148)
            observations.append(expected.index(serialized_children(tile))+1)
        assert observations==[*range(1,13),1]
        print('Sheet',c+1,'independent content matches in exposed order',observations)

def compare_pixels(page):
    """Render normal mirror element next to upright independent contact-sheet art."""
    page.evaluate("""async () => {
      const source=await (await fetch('editions/contact.svg')).text();
      window.samples=[...new DOMParser().parseFromString(source,'image/svg+xml').querySelectorAll('g > svg')];
      const ref=document.createElement('div');
      ref.id='proof-reference';
      ref.style.cssText='position:fixed;top:0;left:0;width:160px;height:148px;z-index:99';
      document.body.append(ref);
      document.head.insertAdjacentHTML('beforeend','<style id="proof-style">#view{width:160px;height:148px;border:none;position:fixed;top:0;left:160px;z-index:98}</style>');
    }""")
    diffs=[]
    references=[]
    screened=[]
    for c in range(3):
        page.keyboard.press(str(c+1))
        for i in range(12):
            page.get_by_role('button',name='Frame '+str(i+1),exact=True).click()
            page.evaluate("""i => {
              const ref=window.samples[i].cloneNode(true);
              for (const attr of ['x','y']) ref.removeAttribute(attr);
              ref.setAttribute('width',160);ref.setAttribute('height',148);
              document.querySelector('#proof-reference').replaceChildren(ref);
            }""",c*12+i)
            snap=Image.open(BytesIO(page.screenshot(clip={'x':0,'y':0,'width':320,'height':148}))).convert('RGB')
            references.append(snap.crop((0,0,160,148)))
            screened.append(snap.crop((160,0,320,148)))
            delta=ImageChops.difference(references[-1],screened[-1])
            diffs.append(sum(ImageStat.Stat(delta).mean)/3)
    print('36 rendered mirror vs. contact-sheet pixel comparisons; worst mean channel difference',round(max(diffs),4),'/255')
    # Raster cache filtering can soften fine edges. Pose identity and handedness
    # must nevertheless win against every other direct and reflected exposure.
    for j,screen in enumerate(screened):
        possible=references[j//12*12:j//12*12+12]
        possible=possible+[ImageOps.mirror(ref) for ref in possible]
        errors=[sum(ImageStat.Stat(ImageChops.difference(screen,ref)).mean)/3 for ref in possible]
        assert errors.index(min(errors))==j%12,(j,errors)
    assert max(diffs)<6,diffs
    print('For each of 36 samples, nearest image among 12 direct + 12 flipped poses is its own upright phase.')
    page.evaluate("document.querySelector('#proof-reference').remove();document.querySelector('#proof-style').remove()")

def browser_checks(images):
    with sync_playwright() as p, tempfile.TemporaryDirectory() as t:
        browser=p.chromium.launch(executable_path=shutil.which('chromium') or shutil.which('chromium-browser'),args=['--no-sandbox','--disable-dev-shm-usage'])
        class Quiet(SimpleHTTPRequestHandler):
            def log_message(self,*args): pass
        server=ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=ROOT))
        Thread(target=server.serve_forever,daemon=True).start()
        url=f'http://127.0.0.1:{server.server_address[1]}/index.html' 
        desktop=browser.new_context(viewport={'width':1280,'height':900},accept_downloads=True)
        page=desktop.new_page()
        errors=[]
        page.on('pageerror',lambda err:errors.append(str(err)))
        page.goto(url)
        assert page.locator('#counter').inner_text()=='FRAME 01 / 12'
        for c in range(3):
            page.keyboard.press(str(c+1))
            page.keyboard.press('ArrowLeft')
            assert '12 / 12' in page.locator('#counter').inner_text()
            page.keyboard.press('ArrowRight')
            assert '01 / 12' in page.locator('#counter').inner_text()
            alltransforms=[]
            for i in range(12):
                page.get_by_role('button',name='Frame '+str(i+1),exact=True).click()
                alltransforms.append(page.locator('#exposure').get_attribute('transform'))
                assert page.locator('#frames [aria-pressed=true]').count()==1
            assert len(set(alltransforms))==12
        compare_pixels(page)
        for c in range(3):
            page.keyboard.press(str(c+1))
            page.locator('#print-sheet').evaluate('(img) => img.decode()')
            page.evaluate("window.didPrint=false;window.print=()=>window.didPrint=true")
            page.locator('#print').click()
            assert page.evaluate("window.didPrint")
            pdf=PdfReader(BytesIO(page.pdf(prefer_css_page_size=True,print_background=True)))
            assert len(pdf.pages)==1
            box=pdf.pages[0].mediabox
            assert abs(float(box.width)*25.4/72-210)<1 and abs(float(box.height)*25.4/72-297)<1
        print('Three selected print actions and one A4 PDF page for each edition verified.')
        page.keyboard.press('2')
        page.locator('#speed').select_option('9')
        page.locator('#play').click()
        page.wait_for_function("document.querySelector('#counter').textContent !== 'FRAME 01 / 12'")
        page.locator('#play').click()
        assert page.locator('#play').get_attribute('aria-pressed')=='false'
        held=page.locator('#counter').inner_text()
        page.wait_for_timeout(330)
        assert held==page.locator('#counter').inner_text()
        page.locator('#frames button').nth(6).click()
        page.evaluate('window.scrollTo(0,0)')
        if images:page.screenshot(path=images/'desktop.png')
        for c in range(3):
            with page.expect_download() as pending:page.locator('.downloads a').nth(c).click()
            downloaded=Path(t)/pending.value.suggested_filename
            pending.value.save_as(downloaded)
            assert downloaded.read_bytes()==(ROOT/'editions'/downloaded.name).read_bytes()
        mobile=browser.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,reduced_motion='reduce',device_scale_factor=1)
        mp=mobile.new_page(); mp.goto(url)
        mp.locator('[data-c="2"]').tap()
        mp.locator('#forward').tap()
        mp.keyboard.press('ArrowRight')
        for _ in range(5):mp.locator('#forward').tap()
        assert '08 / 12' in mp.locator('#counter').inner_text()
        if images:mp.screenshot(path=images/'mobile.png')
        for width in [320,390,620,768,1280]:
            page.set_viewport_size({'width':width,'height':800})
            assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"),width
        page.set_viewport_size({'width':320,'height':710})
        page.keyboard.press('2')
        assert page.locator('#name').inner_text()=='Dead Letter Office'
        assert page.locator('#play').bounding_box()['width']>=44
        assert not errors,errors
        print('Chromium',browser.version,'offline; 36 poses, three wraps, speed, pause/hold, keyboard, touch, narrow layouts, 3 SVG downloads verified.')
        browser.close()
        server.shutdown()
        server.server_close()

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--images',type=Path,help='write real operated desktop/mobile PNGs here')
    args=parser.parse_args()
    if args.images: args.images.mkdir(parents=True,exist_ok=True)
    verify_exports()
    browser_checks(args.images)
