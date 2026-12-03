from pathlib import Path
from tempfile import TemporaryDirectory
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from threading import Thread
from playwright.sync_api import sync_playwright
import json
from proof import analyze
data=json.loads(Path('examples/comparison/comparison.json').read_text())
fixed=[x for x in data['pairs'] if x['before'] and x['before'][1]['below']]
assert len(fixed)==4 and len(data['manual_after'])==4
for x in fixed:
    assert x['after'] and not x['after'][1]['below']
    print(x['members'],round(x['before'][1]['gap_mm'],4),round(x['after'][1]['gap_mm'],4), round(x['delta_mm'],4))
with TemporaryDirectory() as tmp:
    f=Path(tmp)/'affine.svg'
    f.write_text('''<svg xmlns="http://www.w3.org/2000/svg" width="60mm" height="60mm" viewBox="0 0 60 60"><g transform="translate(20 20) rotate(90) scale(2)" stroke="#123" stroke-width="1" stroke-linecap="round" stroke-linejoin="round" fill="none"><path id="g" data-role="grid" d="m0 0 h5 v5 l2 0"/><path id="curve" data-role="grid" d="M0 0 Q1 3 4 5"/></g><circle id="p" data-role="point" cx="27" cy="24" r="2"/><g transform="scale(1 2)"><circle id="skip" r="2"/></g></svg>''')
    w,h,items,manual,rows=analyze(f)
    assert abs(rows[0]['gap_mm']-4)<1e-9 and len(manual)==2
    print('Nested transformed linear path:',rows[0]['gap_mm'],manual)

server=ThreadingHTTPServer(('127.0.0.1',0),SimpleHTTPRequestHandler)
Thread(target=server.serve_forever,daemon=True).start()
base=f'http://127.0.0.1:{server.server_port}/examples/comparison/'
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
    def visible(page):return page.locator('g.w').evaluate_all("els=>els.filter(e=>getComputedStyle(e).display!='none').length")
    legacy=browser.new_page(viewport={'width':375,'height':812})
    legacy.goto(base+'../before/index.html')
    legacy.locator('li a').nth(2).click()
    legacy.get_by_text('打开矢量校样').click()
    assert visible(legacy)==4 and '#' not in legacy.url
    print('V1 reproduced: selected third pair → four marks in SVG')
    legacy.close()
    for label,w,h in [('desktop',1200,820),('mobile',375,812)]:
        page=browser.new_page(viewport={'width':w,'height':h})
        page.goto(base+'index.html')
        assert page.locator('article:visible').count()==4
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        page.screenshot(path=f'evidence/v3-{label}.png')
        for ix,side in [(2,'before'),(0,'after')]:
            page.goto(base+side+'/index.html')
            row=page.locator(f'[data-pair="pair-{ix}"] a')
            if side=='before':row.click()
            else:row.focus();page.keyboard.press('Enter')
            page.locator(f"li.current[data-pair='pair-{ix}']").wait_for()
            assert page.locator('#selected').inner_text().startswith(row.inner_text())
            assert visible(page)==1
            page.locator('#external').focus()
            page.keyboard.press('Enter')
            page.wait_for_url("**/proof.svg#pair-"+str(ix))
            page.locator("g:target").wait_for(state="visible")
            assert page.url.endswith(f'proof.svg#pair-{ix}') and visible(page)==1
            assert page.locator('g:target').get_attribute('id')==f'pair-{ix}'
            page.reload()
            assert visible(page)==1
        page.goto(base+'before/proof.svg')
        assert visible(page)==4
        print(label,'mouse + keyboard handoff, copied SVG reload, four overview marks OK')
        page.close()
    page=browser.new_page()
    for file in ['index.html','before/proof.svg']:
        try:page.goto((Path('examples/comparison')/file).resolve().as_uri())
        except Exception as e:print('Managed file navigation:',str(e).splitlines()[0])
server.shutdown()
