"""Drive the user interface over a local ephemeral HTTP origin. Write repeatable samples and evidence."""
from pathlib import Path
from functools import partial
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from tempfile import TemporaryDirectory
import argparse,json,threading,subprocess,xml.etree.ElementTree as ET
from PIL import Image,ImageChops
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,fmt,*args):pass

def run(out):
    ev=out/'evidence';ev.mkdir(exist_ok=True,parents=True)
    samples=out/'samples';samples.mkdir(exist_ok=True)
    raw={}
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=root))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    with sync_playwright() as api,TemporaryDirectory() as tmp:
        tmp=Path(tmp)
        browser=api.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
        page=browser.new_page(viewport={'width':1360,'height':940},accept_downloads=True)
        errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
        url=f'http://127.0.0.1:{server.server_port}/'
        def load():
            page.goto(url);page.evaluate('document.fonts.ready')
            page.wait_for_function('document.fonts.check("16px LetterSC")')
        def get(expr):return page.evaluate(expr)
        def click(sel):page.locator(sel).click()
        def populate(sel,v):page.locator(sel).fill(str(v));page.locator(sel).press('Tab')
        def download(sel,path):
            with page.expect_download() as item:click(sel)
            item.value.save_as(path)
        def point(x,y):
            return page.evaluate('([x,y])=>{let p=new DOMPoint(x,y).matrixTransform(document.getElementById("page").getScreenCTM());return [p.x,p.y]}',[x,y])
        def drag(a,b):
            page.locator('#page').scroll_into_view_if_needed()
            page.mouse.move(*point(*a));page.mouse.down();page.mouse.move(*point(*b),steps=4);page.mouse.up()
        def reopen(path):
            page.locator('#openfile').set_input_files(path)
            page.wait_for_function('document.getElementById("status").textContent.includes("已重开")')
        load(); assert get('issues')==[],get('issues')
        raw['baseline']=get('({panels:doc.panels.length,lines:doc.lines.length,anchors:Object.keys(doc.anchors).length,zones:doc.zones.length,issues})')
        page.screenshot(path=ev/'desktop.png',full_page=True)
        click('#source')
        script=page.locator('#raw').input_value()
        (samples/'script.txt').write_text(script+'\n');click('.close')
        download('#save',samples/'coast.letter.json')
        click('#exports');download('#svgout',samples/'coast-lettering.svg')
        click('#exports');download('#pngout',samples/'coast-proof.png')
        xml=ET.parse(samples/'coast-lettering.svg').getroot();ns={'s':'http://www.w3.org/2000/svg'}
        text=xml.findall('.//s:text',ns);groups=xml.findall('s:g',ns);assert len(text)==12 and [x.attrib['id'] for x in groups]==[f'D{i:02}' for i in range(1,13)]
        assert not xml.findall('.//s:image',ns)
        with Image.open(samples/'coast-proof.png') as proof:
            proof.load();assert proof.size==(960,650);assert ImageChops.difference(proof.convert('RGB'),Image.open(root/'assets/coast.png').convert('RGB')).getbbox()
        # Open the downloaded SVG in a fresh browser document; inspect actual text geometry.
        svgpage=browser.new_page();svgpage.route('**/test-export.svg',lambda route:route.fulfill(path=samples/'coast-lettering.svg',content_type='image/svg+xml'));svgpage.goto(url+'test-export.svg');svgpage.evaluate('document.fonts.ready')
        metrics=svgpage.evaluate("""()=>[...document.querySelectorAll('svg > g')].map(g=>({id:g.id,lines:[...g.querySelectorAll('tspan')].map(t=>[t.textContent,t.getComputedTextLength()])}))""")
        svgpage.close()
        # Inkscape's independent text engine opens printable SVG and exposes text-node boxes.
        independent=xml
        for idx,t in enumerate(text):t.set('id',f'Probe{idx+1}')
        ET.register_namespace('',ns['s']);ET.ElementTree(independent).write(tmp/'probe.svg',encoding='utf-8')
        result=subprocess.run(['inkscape',str(tmp/'probe.svg'),'--query-all'],capture_output=True,text=True,check=True)
        rows=[line for line in result.stdout.splitlines() if line.startswith('Probe')]
        assert len(rows)==len(metrics)
        lookup={r.split(',')[0]:r.split(',')[1:] for r in rows}
        for i,m in enumerate(metrics,1):
            width=float(lookup['Probe'+str(i)][2])
            assert abs(width-max(t[1] for t in m['lines']))<=m['lines'][0][1]*.18+2,(m,width)
        subprocess.run(['inkscape',str(tmp/'probe.svg'),'-o',str(tmp/'inkscape.png')],capture_output=True,check=True)
        with Image.open(tmp/'inkscape.png') as second:
            alpha=second.convert('RGBA').getchannel('A');assert alpha.getpixel((0,0))==0 and alpha.getpixel((134,59))>0
            raw['export']={'textNodes':len(text),'ids':[g.attrib['id'] for g in groups],'chromium':metrics,'inkscapeTextBoxes':rows,'alphaRange':alpha.getextrema(),'dimensions':second.size}
        # Mouse operation and independent tail adjustment.
        b0=get('({...selected(),tip:tip(selected())})')
        drag([b0['x'],b0['y']],[b0['x']+10,b0['y']+7])
        assert get('selected().x')==b0['x']+10 and get('tip(selected())')==b0['tip']
        a=b0['tip'];drag([a['x'],a['y']],[a['x']-17,a['y']-9])
        assert get('selected().dx')==-17;click('summary');click('#retie');assert get('tip(selected())')==b0['tip']
        # Make each warning by editing the real controls; then repair it.
        populate('[data-num="x"]',240);populate('[data-num="y"]',207)
        assert get('issues.some(x=>x.kind==="遮挡")')
        click('#review');page.locator('.warnRow',has_text='遮挡').first.get_by_role('button',name='保留此安排').click();assert get('doc.waivers.length')==1
        page.locator('.warnRow',has_text='遮挡').first.get_by_role('button',name='定位对白').click()
        populate('[data-num="x"]',b0['x']);populate('[data-num="y"]',b0['y'])
        # Aim the first tail far right to cut the opposite return tail.
        populate('[data-num="dx"]',670)
        assert get('issues.some(x=>x.kind==="穿尾")'),get('issues')
        raw['crossing']=get('issues.filter(x=>x.kind==="穿尾")')
        click('#retie');assert not get('issues.some(x=>x.kind==="穿尾")')
        verylong='雾散之前 Wait for the bell. '*20;page.locator('#copy').fill(verylong)
        assert get('issues.some(x=>x.kind==="溢出")');click('#exports');click('#svgout');assert '未排入' in page.locator('#exportstatus').inner_text();click('.close')
        page.locator('#copy').fill('等雾散。Wait for me.');assert not get('issues.some(x=>x.kind==="溢出")')
        click('#down');assert get('doc.lines[1].id')=='D01';click('#up')
        raw['savedEdit']=get('({...selected(),tip:tip(selected())})')
        download('#save',tmp/'edited.json');load();reopen(tmp/'edited.json')
        assert get('({...selected(),tip:tip(selected())})')==raw['savedEdit']
        old=get('JSON.stringify(doc)');(tmp/'broken.json').write_text('{"version":1}')
        page.locator('#openfile').set_input_files(tmp/'broken.json')
        page.wait_for_function('document.getElementById("status").textContent.includes("未载入")');assert get('JSON.stringify(doc)')==old
        raw['recoverableFailure']=page.locator('#status').inner_text()
        # Alternate row direction changes panel traversal while stable dialogue IDs are preserved.
        click('#preview');assert get('document.querySelectorAll("#page text").length')==1
        for _ in range(4):click('#next')
        assert get('selected().id')=='D05'
        page.locator('#direction').select_option('rtl')
        for _ in range(4):click('#next')
        assert get('selected().id')=='D09';raw['rtl']=get('readingOrder().map(b=>b.id)')
        page.screenshot(path=ev/'rtl-preview.png',full_page=True)
        click('#edit')
        # Author chooses the other side first within each row on an RTL edition.
        for pid in ['P1','P2','P3']:
            click('#panels [data-panel="'+pid+'"]')
            ids=get('doc.lines.filter(b=>b.panel===currentPanel).map(b=>b.id)')
            for index in [1,3]:
                click('[data-line="'+ids[index]+'"]')
                if not page.locator('details').evaluate('(n)=>n.open'):click('summary')
                click('#up')
        assert not get('issues.some(w=>w.kind==="读序")');raw['rtlEdited']=get('readingOrder().map(b=>b.id)')
        download('#save',samples/'coast-rtl.letter.json')
        click('[data-line="D09"]');click('#mark');click('#anchor');page.mouse.click(*point(411,521));assert get('doc.anchors[key(selected())]')=={'x':411,'y':521}
        click('#mark');click('#addzone');drag([515,400],[540,429]);assert get('doc.zones.length')==7
        click('#source');page.locator('#raw').fill('D01 | P99 | 谁 | 无效');click('#apply');assert '第 1 行' in page.locator('#error').inner_text()
        page.locator('#artfile').set_input_files(root/'assets/coast.png');page.wait_for_function('doc.lines.length===1')
        click('#mark');click('#resizepanel');drag([10,12],[945,274]);assert get('doc.panels[0].x')==10
        click('#mark');click('#addpanel');drag([10,285],[473,637]);assert get('doc.panels.length')==2
        click('#source');page.locator('#raw').fill('D17 | P2 | 舟 | Test the light.');click('#apply');assert get('selected().id')=='D17'
        raw['fromImage']=get('({panel:panel(),line:selected(),anchor:doc.anchors[key(selected())]})')
        page.set_viewport_size({'width':390,'height':844});load()
        page.emulate_media(reduced_motion='reduce')
        assert get('document.documentElement.scrollWidth<=innerWidth')
        page.screenshot(path=ev/'mobile.png',full_page=True)
        page.locator('#zoom').select_option('3');assert get('document.querySelector(".drawing").scrollWidth > document.querySelector(".drawing").clientWidth*2.8')
        page.screenshot(path=ev/'mobile-detail.png',full_page=True);page.locator('#zoom').select_option('1')
        click('[data-line="D04"]');page.locator('#copy').fill('明天见。');assert get('selected().text')=='明天见。'
        page.locator('#width').focus();old=get('selected().w');page.keyboard.press('ArrowRight');assert get('selected().w')==old+1
        raw['mobile']={'viewport':390,'overflow':get('document.documentElement.scrollWidth>innerWidth'),'keyboardWidth':get('selected().w'),'selected':get('active')}
        load()
        page.locator('#zoom').select_option('3')
        click('#panels [data-panel="P3"]');click('[data-line="D12"]')
        def in_view():
            return get("""(()=>{const v=document.querySelector('.drawing').getBoundingClientRect(),
                b=document.querySelector('#page #' + active + ' text').getBoundingClientRect();
                return {id:active,visible:b.left>=v.left-1 && b.right<=v.right+1 &&
                  b.top>=v.top-1 && b.bottom<=v.bottom+1,
                  x:Math.round(b.x-v.x),y:Math.round(b.y-v.y),width:Math.round(v.width)}})()""")
        assert in_view()['visible'],in_view()
        raw['zoomSelection']=in_view()
        click('#preview')
        for _ in range(11):
            assert in_view()['visible'],in_view()
            click('#next')
        assert in_view()['visible'] and get('active')=='D12'
        page.locator('.drawing').scroll_into_view_if_needed()
        page.screenshot(path=ev/'mobile-follow.png')
        load();click('#source')
        page.locator('#raw').fill('D01 | P1 | 阿舟 | 第一句。\nD02 | P1 | 阿舟 | 第二句。')
        click('#apply');click('[data-line="D02"]');click('summary')
        populate('[data-num="x"]',134);populate('[data-num="y"]',59)
        hidden=lambda:get('issues.filter(w=>w.kind==="遮字")')
        assert len(hidden())==1 and 'D01' in hidden()[0]['msg'] and 'D02' in hidden()[0]['msg']
        raw['inkCover']=hidden()[0]
        click('#exports');click('#svgout')
        assert '遮字' in page.locator('#exportstatus').inner_text() or '覆盖' in page.locator('#exportstatus').inner_text()
        click('.close');click('#review')
        row=page.locator('.warnRow',has_text='遮字')
        row.get_by_role('button',name='定位对白').click()
        assert get('active')=='D01'
        click('#review');page.locator('.warnRow',has_text='遮字').get_by_role('button',name='保留此安排').click();click('.close')
        click('#exports');download('#svgout',tmp/'accepted-overlap.svg')
        click('[data-line="D02"]');populate('[data-num="x"]',int(get('doc.lines[0].x+selected().w/2')))
        assert hidden(), 'an edge through the text must be detected'
        populate('[data-num="x"]',int(get('doc.lines[0].x+doc.lines[0].w/2+selected().w/2')))
        assert not hidden(), 'touching balloon rims do not cover ink'
        assert not errors,errors;raw['pageErrors']=errors;browser.close()
    server.shutdown();(ev/'checks.json').write_text(json.dumps(raw,ensure_ascii=False,indent=2)+'\n')
    print('PASS: mouse, keyboard, 3 warnings and repairs, import, save/reopen, RTL/LTR, SVG, Inkscape, PNG, mobile.')
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--out',type=Path,required=True)
    run(parser.parse_args().out.resolve())
