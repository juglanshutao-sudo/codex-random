"""Compare actual browser proofs and downloaded vector files for a new artwork."""
import functools, http.server, json, pathlib, sys, tempfile, threading
import xml.etree.ElementTree as ET
from playwright.sync_api import sync_playwright

ROOT=pathlib.Path(__file__).resolve().parents[1]
DEST=pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else pathlib.Path(tempfile.mkdtemp())
DEST.mkdir(parents=True,exist_ok=True)
NS='{http://www.w3.org/2000/svg}'
DRAFT={
    'version':1,'title':'渡口 · 套印校版','cycles':3,
    'vertices':[[0,0],[12,0],[12,8],[0,8]],
    'pens':[{'at':[6,4],'ink':'#315541'},{'at':[-8,19],'ink':'#964425'},
            {'at':[1,15],'ink':'#315541'}]
}
class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
def get_svg(page,button,file):
    with page.expect_download() as d: page.locator('#'+button).click()
    d.value.save_as(file)
    return ET.parse(file).getroot()
def equal_preview(page,output):
    assert page.locator('#stage').get_attribute('viewBox')==output.get('viewBox')
    attrs=['fill','stroke','stroke-width','stroke-linecap','stroke-linejoin','d']
    drawn=page.locator('#stage g path').evaluate_all(
        '(nodes,attrs)=>nodes.map(n=>attrs.map(a=>n.getAttribute(a)))',attrs)
    expected=[[e.get(a) for a in attrs] for e in output.iter(NS+'path')]
    assert drawn==expected and len(drawn)>0
    return len(drawn)
def activate(page,selector,mobile):
    el=page.locator(selector)
    if mobile: el.tap()
    else: el.focus();el.press('Enter')
with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw, http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Handler,directory=str(ROOT))) as server:
    threading.Thread(target=server.serve_forever,daemon=True).start()
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
    for size in [(1440,900),(390,844)]:
        mobile=size[0]<600
        ctx=browser.new_context(viewport=dict(zip(['width','height'],size)),has_touch=mobile,is_mobile=mobile)
        page=ctx.new_page()
        errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto(f'http://127.0.0.1:{server.server_port}/')
        page.locator('#file').set_input_files({'name':'ferry.json','mimeType':'application/json','buffer':json.dumps(DRAFT).encode()})
        page.wait_for_function("document.getElementById('workName').textContent.includes('渡口')")
        activate(page,'#art',mobile)
        assert page.locator('#readings').is_hidden() and page.locator('#transport').is_hidden()
        svg=get_svg(page,'export',pathlib.Path(tmp)/'ferry.svg')
        n=equal_preview(page,svg)
        assert len(svg.findall(NS+'g'))==3
        page.evaluate('document.fonts.ready')
        page.screenshot(path=DEST/f'v2-proof-{size[0]}.png')
        activate(page,'#motion',mobile)
        assert page.locator('#readings').is_visible()
        before=page.locator('#scrub').input_value()
        activate(page,'#play',mobile);page.wait_for_timeout(220);activate(page,'#play',mobile)
        assert page.locator('#scrub').input_value()!=before
        assert not errors
        print(f'{size[0]}x{size[1]}: {n} identical paths, viewBox {svg.get("viewBox")}; all six path attributes matched, static controls hidden, motion resumed.')
        ctx.close()
    browser.close()
