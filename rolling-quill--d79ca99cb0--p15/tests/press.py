"""Compare actual browser proofs and downloaded vector files for a new artwork."""
import functools, http.server, json, pathlib, sys, tempfile, threading
import xml.etree.ElementTree as ET
import zipfile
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
    else: el.focus();el.press('Space' if selector=='#marks' else 'Enter')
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
        activate(page,'#art',mobile)
        activate(page,'#press summary',mobile)
        page.locator('#pass').select_option('#315541')
        assert page.locator('#earlier').is_disabled()
        activate(page,'#later',mobile)
        assert page.locator('#later').is_disabled() and '2 / 2' in page.locator('#passInfo').inner_text()
        activate(page,'#marks',mobile)
        single=get_svg(page,'export',pathlib.Path(tmp)/'single.svg')
        assert equal_preview(page,single)==3
        with page.expect_download() as pending: page.locator('#pack').click()
        packed=pathlib.Path(tmp)/'separated.zip'
        pending.value.save_as(packed)
        with zipfile.ZipFile(packed) as z:
            assert z.testzip() is None
            manifest=json.loads(z.read('manifest.json'))
            passes=manifest['passes']
            assert [p['ink'] for p in passes]==['#964425','#315541']
            assert [p['pens'] for p in passes]==[[2],[1,3]]
            proofs=[ET.fromstring(z.read(p['file'])) for p in passes]
            assert all(proof.attrib==svg.attrib for proof in proofs)
            individual=[[p.get('d') for p in el.iter(NS+'path')] for el in proofs]
            assert len(individual[0])==2 and len(individual[1])==3
            assert individual[0][-1]==individual[1][-1] and individual[0][-1].count('M')==8
            assert [p.attrib for p in single.iter(NS+'path')]==[p.attrib for p in proofs[1].iter(NS+'path')]
            preview=ET.fromstring(z.read('overprint.svg'))
            all_paths=list(svg.iter(NS+'path'))
            assert [path.get('d') for path in preview.iter(NS+'path')]==[all_paths[i].get('d') for i in [1,0,2]]+[individual[0][-1]]
        page.evaluate('window.scrollTo(0,0)')
        page.screenshot(path=DEST/f'v3-separation-{size[0]}.png')
        page.locator('#pass').select_option('')
        master=get_svg(page,'export',pathlib.Path(tmp)/'master.svg')
        assert equal_preview(page,master)==4
        page.reload();activate(page,'#art',mobile);activate(page,'#press summary',mobile)
        assert page.locator('#marks').is_checked()
        assert page.locator('#pass option').nth(1).get_attribute('value')=='#964425'
        activate(page,'#marks',mobile)
        clear=get_svg(page,'export',pathlib.Path(tmp)/'no-cross.svg')
        assert equal_preview(page,clear)==3
        print(f'{size[0]}x{size[1]}: 2 ink passes, reordered to rust then green; manifest pens [[2],[1,3]], ZIP CRC verified, all viewBoxes/dimensions and four corner marks registered; overprint path order [2,1,3]; saved order and marks restored, marks can be removed.')
        assert not errors
        ctx.close()
    browser.close()
