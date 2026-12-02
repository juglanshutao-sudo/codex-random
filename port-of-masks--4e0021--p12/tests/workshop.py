"""Build three original workshop drawings through Chromium; hang, reorder and transport the show."""
import argparse
import json
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import subprocess
import xml.etree.ElementTree as ET
from playwright.sync_api import sync_playwright, expect

ROOT=Path(__file__).resolve().parents[1]
NS={'s':'http://www.w3.org/2000/svg'}
args=argparse.ArgumentParser()
args.add_argument('--record',action='store_true')
retain=args.parse_args().record
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=ROOT))
Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/index.html'

with TemporaryDirectory(prefix='port-masks-workshop-') as tmp,sync_playwright() as pw:
    tmp=Path(tmp)
    out=ROOT/'evidence' if retain else tmp
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    for width in [1280,390]:
        case=tmp/str(width)
        case.mkdir()
        ctx=browser.new_context(viewport={'width':width,'height':850}, accept_downloads=True)
        page=ctx.new_page()
        page.on('dialog',lambda d:d.accept())
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto(url)
        def action(id):return page.locator('[data-do="'+id+'"]').first
        def save(id,path):
            with page.expect_download() as event:action(id).click()
            event.value.save_as(path)
        def names():return page.locator('.wallCards .poster b').all_text_contents()
        titles=['Mackerel Moon','Net & Needle','Third Watch']
        for n,title in enumerate(titles):
            for i in range(3):
                page.locator('#block').select_option(str((n+i)%3))
                if i<2:page.locator('#seam').select_option(str((n+i)%4))
                page.locator('#width').select_option('0')
                action('ink2' if i!=0 else 'ink1').click()
                box=page.locator('#board').bounding_box()
                def put(x,y):
                    return (box['x']+box['width']*x/360,box['y']+box['height']*y/160)
                motif=[[(61,39),(68,35),(76,39),(83,34),(90,38)],
                       [(266,110),(272,107),(279,111),(286,108)],
                       [(97,143),(104,140),(113,143),(121,139),(128,141)]][i]
                motif=[(x+n*2,y-n*2) for x,y in motif]
                page.mouse.move(*put(*motif[0]))
                page.mouse.down()
                for xy in motif[1:]:page.mouse.move(*put(*xy),steps=2)
                page.mouse.up()
                action('seal').click()
                if n==0 and i==0:save('save',case/'closed.json')
                action('open').click()
            page.locator('#editionName').fill(title)
            save('save',case/f'{n}.json')
            if n==0:
                action('hang').click()
                assert names()==[title]
                page.locator('#deskNav').click()
            if n<2:action('new').click()
        page.locator('#galleryNav').click()
        action('workshop').click()
        page.locator('#wallAddFile').set_input_files([case/'1.json',case/'closed.json'])
        expect(page.locator('#notice')).to_contain_text('unfold')
        assert names()==titles[:1]
        page.locator('#wallAddFile').set_input_files([case/'1.json',case/'2.json'])
        expect(page.locator('.wallCards .poster')).to_have_count(3)
        assert names()==titles
        action('earlier').click()
        action('earlier').click()
        wanted=[titles[2],titles[0],titles[1]]
        assert names()==wanted
        page.reload()
        page.locator('#galleryNav').click()
        action('workshop').click()
        assert names()==wanted
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        page.screenshot(path=out/f'workshop-{width}.png',full_page=True)
        wallfile=out/'workshop-wall.json' if width==1280 else case/'wall.json'
        imagefile=out/'workshop.svg' if width==1280 else case/'wall.svg'
        save('wallSave',wallfile)
        save('wallPrint',imagefile)
        saved=json.loads(wallfile.read_text())
        assert [d['name'] for d in saved['editions']]==wanted
        root=ET.parse(imagefile).getroot()
        assert len(root.findall('.//s:clipPath',NS))==9
        texts=[e.text for e in root.findall('.//s:text',NS)]
        assert [t for t in texts if t in wanted]==wanted
        assert root.get('viewBox')=='0 0 1120 648'
        action('remove').click()
        assert len(names())==2
        save('wallPrint',case/'pair.svg')
        assert ET.parse(case/'pair.svg').getroot().get('viewBox')=='0 0 760 648'
        action('remove').click()
        save('wallPrint',case/'solo.svg')
        assert ET.parse(case/'solo.svg').getroot().get('viewBox')=='0 0 400 648'
        # Reject a forged wall containing a still-sealed drawing. No partial load.
        saved['editions'][1]=json.loads((case/'closed.json').read_text())
        page.locator('#wallOpenFile').set_input_files({'name':'unopened.json','mimeType':'application/json','buffer':json.dumps(saved).encode()})
        expect(page.locator('#notice')).to_contain_text('unfold')
        assert len(names())==1
        assert not errors,errors
        ctx.close()
        ctx=browser.new_context(viewport={'width':width,'height':850},accept_downloads=True)
        page=ctx.new_page()
        page.goto(url)
        page.locator('#galleryNav').click()
        action('workshop').click()
        expect(page.locator('.emptyWall')).to_be_visible()
        page.locator('#wallOpenFile').set_input_files(wallfile)
        expect(page.locator('.wallCards .poster')).to_have_count(3)
        assert names()==wanted
        save('wallPrint',case/'reopened.svg')
        assert (case/'reopened.svg').read_bytes()==imagefile.read_bytes()
        print(width,'three original relays, mixed sealed input rejected atomically, live hang, reorder, reload, 1/2/3-mask prints, portable wall reopen into clean profile, identical SVG PASS')
        ctx.close()
    browser.close()
    exported=out/'workshop.svg'
    subprocess.run(['inkscape',str(exported),'--export-width=760','--export-filename='+str(out/'workshop-render.png')],check=True,capture_output=True)
    print('Workshop broadside independently rendered via Inkscape.')
