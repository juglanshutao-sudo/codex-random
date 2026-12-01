"""Run the studio on an ephemeral loopback HTTP server. Browser executable may be set with CHROMIUM."""
import os, sys, json, tempfile, threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from xml.etree import ElementTree as ET
from playwright.sync_api import expect, sync_playwright
root=Path(__file__).resolve().parents[1]
out=Path(sys.argv[1]) if len(sys.argv)>1 else root/'evidence'
out.mkdir(exist_ok=True,parents=True)
class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(QuietHandler,directory=str(root)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url='http://127.0.0.1:'+str(server.server_port)+'/index.html'
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox','--disable-dev-shm-usage'])
    page=browser.new_page(viewport={'width':1440,'height':950},device_scale_factor=1)
    errors=[]
    page.on('pageerror',lambda e: errors.append(str(e)))
    page.goto(url)
    page.locator('#sheet svg').wait_for()
    page.screenshot(path=str(out/'desktop.png'))
    page.context.set_offline(True)
    page.get_by_role('button', name='Rule editor').click()
    for title in ['W'*30,'寬'*30,'🌿'*30]:
        page.locator('#printTitle').fill(title);page.locator('.apply').click()
        bounds=page.locator('#sheet text[font-style="italic"]').evaluate('(t)=>{const b=t.getBBox();return [b.x,b.x+b.width]}')
        assert bounds[0]>25 and bounds[1]<615,(title,bounds)
    page.locator('#printTitle').fill('Unapplied draft')
    page.locator('#composeTab').click();page.locator('[data-pass="4"]').click()
    page.locator('#grammarTab').click();assert page.locator('#printTitle').input_value()=='Unapplied draft'
    page.locator('#axiom').fill('bad');page.locator('.apply').click()
    assert 'Starting grid needs' in page.locator('#notice').inner_text()
    page.locator('#axiom').fill('DaAc/bCdd');page.locator('#ruleD').fill('ca/dA')
    page.locator('#printTitle').fill('Proof & Pull');page.locator('.apply').click()
    assert page.locator('#sheet title').text_content()=='Proof & Pull'
    page.locator('#composeTab').click()
    page.locator('#seed').fill('8791');page.locator('#seed').press('Tab')
    page.locator('[data-pass="3"]').click();page.locator('[data-palette="lagoon"]').click()
    page.locator('[data-plate="2"]').click()
    assert not page.locator('#sheet #ink-1').is_visible()
    with page.expect_download() as dl: page.locator('#exportBtn').click()
    with tempfile.TemporaryDirectory() as tmp:
        fp=Path(tmp)/'proof.svg';dl.value.save_as(fp)
        doc=ET.parse(fp).getroot();ns={'s':'http://www.w3.org/2000/svg'}
        meta=json.loads(doc.find('s:metadata',ns).text)
        assert [n.get('id') for n in doc.findall('s:g',ns)]==['paper','ink-1','ink-2','ink-3']
        assert meta['seed']==8791 and meta['rules']['D']=='ca/dA'
        page.locator('#preset').select_option('1');page.locator('#file').set_input_files(fp)
        page.wait_for_function("document.querySelector('#sheet title').textContent==='Proof & Pull'")
        assert json.loads(page.locator('#sheet metadata').text_content())==meta
        for i in range(1,4):
            with page.expect_download() as film: page.locator(f'[data-film="{i}"]').click()
            filmfile=Path(tmp)/f'ink-{i}.svg';film.value.save_as(filmfile)
            tree=ET.parse(filmfile).getroot()
            groups=tree.findall('s:g',ns);assert [g.get('id') for g in groups]==[f'ink-{i}']
            assert groups[0].get('fill')=='#000000' and json.loads(tree.find('s:metadata',ns).text)==meta
        page.locator('#preset').select_option('2');page.locator('#file').set_input_files(filmfile)
        page.wait_for_function("document.querySelector('#sheet title').textContent==='Proof & Pull'")
        page.context.set_offline(False)
        page.reload();assert json.loads(page.locator('#sheet metadata').text_content())==meta
    page.locator('#grammarTab').click();page.locator('[data-plate="2"]').click()
    page.screenshot(path=str(out/'rule-editor-ink.png'))
    page.locator('#composeTab').click();page.locator('#preset').select_option('0')
    page.locator('#file').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':b'{}'})
    expect(page.locator('#notice')).to_contain_text('version 1')
    assert page.locator('#sheet title').text_content()=='Signal Bloom'
    mobile=browser.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,device_scale_factor=1)
    mobile.goto(url);mobile.screenshot(path=str(out/'mobile.png'),full_page=True)
    assert mobile.evaluate('document.documentElement.scrollWidth === innerWidth')
    mobile.get_by_text('Controls ↓').tap();mobile.locator('#shuffleSeed').tap()
    assert mobile.locator('#seed').input_value()!='214'
    assert not errors,errors
    print(json.dumps({'chromium':browser.version,'desktop':[1440,950],'mobile':[390,844],'passed':['wide title fit (W, CJK, emoji)','grammar draft survives compose','invalid grammar','new grammar + title','seed + passes + palette','plate isolation','offline editing and download','editable layered export','three transparent film exports','film reopening','SVG import','reload draft','invalid import preserves plate','390px no overflow','touch controls'],'pageErrors':errors},indent=2))
    browser.close()
