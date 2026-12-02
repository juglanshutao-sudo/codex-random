"""Exercise the diptych and inspection workflows on desktop and touch."""
import functools
import http.server
import json
import pathlib
import tempfile
import threading
from xml.etree import ElementTree as ET
from playwright.sync_api import sync_playwright

ROOT=pathlib.Path(__file__).resolve().parents[1]
EV=ROOT/'evidence'

class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*_): pass


def set_slider(page,field,value):
    slider=page.locator('#'+field)
    slider.focus()
    slider.press('Home')
    minimum=int(slider.get_attribute('min'))
    for _ in range(value-minimum): slider.press('ArrowRight')


def download(page,button,path):
    with page.expect_download() as pending: page.locator('#'+button).click()
    pending.value.save_as(path)


def run():
    handler=functools.partial(Handler,directory=str(ROOT))
    with http.server.ThreadingHTTPServer(('127.0.0.1',0),handler) as server, sync_playwright() as pw, tempfile.TemporaryDirectory() as temp:
        threading.Thread(target=server.serve_forever,daemon=True).start()
        browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
        page=browser.new_page(viewport={'width':1440,'height':900})
        errors=[]
        page.on('pageerror',lambda exc:errors.append(str(exc)))
        url=f'http://127.0.0.1:{server.server_port}'
        page.goto(url)
        page.locator('#seed').fill('4294967295')
        page.locator('#depth').focus()
        page.keyboard.press('End')
        page.locator('#angle').focus()
        page.keyboard.press('End')
        page.get_by_role('button',name='Pair angles').click()
        assert page.locator('#angle').input_value()=='174'
        assert '179°' in page.locator('#held-caption').text_content()
        page.get_by_role('button',name='Single print').click()
        set_slider(page,'angle',90)
        set_slider(page,'frame',6)
        page.get_by_label('Inspect contact').check()
        repeat=page.locator('#inspection').text_content()
        assert 'contact 4 within' in repeat and '2 contacts apart' in repeat
        page.get_by_role('button',name='Pair angles').click()
        assert page.locator('#angle').input_value()=='95'
        baseline=page.locator('#held-plate').inner_html()
        page.locator('#seed').fill('0')
        page.get_by_role('button',name='Triangle',exact=True).click()
        page.get_by_role('button',name='Garnet ink').click()
        set_slider(page,'frame',14)
        assert baseline==page.locator('#held-plate').inner_html()
        nonrepeat=page.locator('#inspection').text_content()
        assert 'No earlier outgoing state' in nonrepeat
        page.get_by_label('Inspect contact').uncheck()
        saved=pathlib.Path(temp)
        for name,button in [('pair.svg','export'),('pair.json','save')]: download(page,button,saved/name)
        ns={'s':'http://www.w3.org/2000/svg'}
        svg=ET.parse(saved/'pair.svg').getroot()
        standalone=browser.new_page(viewport={'width':1600,'height':700})
        standalone.route('**/downloaded-pair.svg',lambda route:route.fulfill(path=saved/'pair.svg',content_type='image/svg+xml'))
        standalone.goto(url+'/downloaded-pair.svg')
        standalone_leaves=standalone.locator('svg svg').evaluate_all('(leaves)=>leaves.map(s=>s.getBoundingClientRect().toJSON())')
        assert len(standalone_leaves)==2 and standalone_leaves[0]['right']<standalone_leaves[1]['left']
        assert standalone_leaves[0]['width']==standalone_leaves[1]['width']==720
        standalone.close()
        obj=json.loads((saved/'pair.json').read_text())
        assert svg.get('viewBox')=='0 0 1492 556'
        assert len(svg.findall('.//s:polyline',ns))==18
        assert obj==json.loads(svg.find('s:metadata',ns).text)
        first,second=obj['held'],obj['working']
        assert (first['settings']['angle'],first['steps'],first['settings']['seed'])==(90,6,4294967295)
        assert (second['settings']['angle'],second['steps'],second['settings']['seed'])==(95,14,0)
        oldheld=page.locator('#held-plate').inner_html()
        oldlive=page.locator('#plate').inner_html()
        page.get_by_role('button',name='Swap A and B').click()
        assert page.locator('#angle').input_value()=='90'
        for name in ['pair.svg','pair.json']:
            page.get_by_role('button',name='Single print').click()
            page.locator('#file').set_input_files(str(saved/name))
            page.wait_for_function("document.querySelector('#mount').classList.contains('paired')")
            assert page.locator('#held-plate').inner_html()==oldheld
            assert page.locator('#plate').inner_html()==oldlive
        broken=json.loads(json.dumps(obj)); broken['held']['settings']['ink']=['juniper']
        page.locator('#file').set_input_files({'name':'bad-pair.json','mimeType':'application/json','buffer':json.dumps(broken).encode()})
        page.wait_for_function("document.querySelector('#status').textContent.includes('outside the supported range')")
        assert page.locator('#held-plate').inner_html()==oldheld and page.locator('#plate').inner_html()==oldlive
        page.locator('#frame').focus()
        page.keyboard.press('Home')
        page.get_by_label('Inspect contact').check()
        assert 'zero' in page.locator('#inspection').text_content()
        page.get_by_label('Inspect contact').uncheck()
        page.get_by_role('button',name='Single print').click()
        # Compose a matched family with exactly one changed parameter.
        page.get_by_role('button',name='Hexagon',exact=True).click()
        page.get_by_role('button',name='Ultramarine ink').click()
        page.locator('#seed').fill('2249')
        set_slider(page,'angle',32)
        set_slider(page,'depth',24)
        page.locator('#frame').focus();page.keyboard.press('End')
        page.get_by_role('button',name='Pair angles').click()
        assert page.locator('#difference').text_content()=='A to B · 32° → 37°'
        page.evaluate('document.activeElement.blur()');page.evaluate('document.fonts.ready')
        page.screenshot(path=str(EV/'desktop-v3.png'))
        with page.expect_download() as sample: page.locator('#export').click()
        sample.value.save_as(EV/'angle-study.svg')
        mobile=browser.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,device_scale_factor=1)
        mobile.on('pageerror',lambda exc:errors.append(str(exc)))
        mobile.goto(url)
        mobile.get_by_role('button',name='Triangle',exact=True).tap()
        mobile.get_by_role('button',name='Pair angles').tap()
        mobile.get_by_role('button',name='Garnet ink').tap()
        mobile.get_by_role('button',name='Swap A and B').tap()
        mobile.locator('#inspect').tap()
        assert mobile.locator('#inspection').is_visible()
        assert mobile.evaluate('document.documentElement.scrollWidth===innerWidth')
        dims=mobile.locator('#held-plate, #plate').evaluate_all('(els)=>els.map(e=>e.getBoundingClientRect().toJSON())')
        assert dims[1]['top']>dims[0]['bottom']
        mobile.evaluate('window.scrollTo(0,0)');mobile.evaluate('document.fonts.ready')
        mobile.screenshot(path=str(EV/'mobile-v3.png'),full_page=True)
        assert not errors,errors
        stats={'browser':browser.version,'pair_svg_size':[1492,556],'independent_ray_polylines':18,'standalone_leaf_widths':[720,720],'observed_edge_return':repeat,'observed_unmatched_state':nonrepeat,'svg_json_pair_replay':'both leaves identical','partial_frames':[6,14],'seed_extrema':[0,4294967295],'high_angle_pair':[179,174],'max_depth':96,'malformed_pair_preserved_both':True,'touch_stacked':True,'desktop':[1440,900],'phone':[390,844],'errors':errors}
        (EV/'v3-editions.json').write_text(json.dumps(stats,indent=2)+'\n')
        print(json.dumps(stats,indent=2))
        browser.close();server.shutdown()


if __name__=='__main__':run()
