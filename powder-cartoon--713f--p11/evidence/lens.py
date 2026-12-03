"""Review regressions, physical/view scale, recipe round trips and mobile crop."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import json, sys, tempfile
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[1]
out=Path(sys.argv[1]) if len(sys.argv)>1 else Path(tempfile.mkdtemp(prefix='pounce-lens-'))
out.mkdir(parents=True,exist_ok=True)
class Handler(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
srv=ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=root))
Thread(target=srv.serve_forever,daemon=True).start()
def upload(p,r):
    p.locator('#import').set_input_files({'name':'recipe.json','mimeType':'application/json','buffer':json.dumps(r).encode()})
def download(p,what):
    with p.expect_download() as dl: p.locator('[data-export="'+what+'"]').click()
    return Path(dl.value.path()).read_bytes()
summary={}
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
    p=b.new_page(viewport={'width':1280,'height':900},accept_downloads=True)
    p.goto('http://127.0.0.1:'+str(srv.server_port)+'/index.html')
    r=json.loads((root/'plates/luna-recipe.json').read_text())
    r.update(spacing=1.273,spread=.423,dx=.04,dy=-.001,seed=99)
    upload(p,r);p.wait_for_function('document.querySelector("#dx").value==="0.04"')
    for k in ('spacing','spread','dx','dy'):
        assert float(p.locator('#'+k).input_value())==float(p.locator('#v-'+k).inner_text().split()[0])==r[k]
    assert json.loads(download(p,'recipe'))==r
    print_before=download(p,'proof')
    assert b'translate(0.128 -0.0032)' in print_before
    upload(p,{**r,'spacing':1.2731})
    p.wait_for_function('document.querySelector("#status").textContent.includes("0.001")')
    assert json.loads(download(p,'recipe'))==r
    # Same seed and geometry remain available for export while inspecting.
    p.locator('#compare').click()
    assert download(p,'proof')==print_before
    p.locator('#dx').fill('2.7');p.locator('#dy').fill('-0.9')
    p.wait_for_function('document.querySelector("#lens-note").textContent.includes("-0.9")')
    for name,expected in [('tiger','115 122 80 56'),('sphinx','183 129 80 56'),('luna','167 130 80 56')]:
        p.locator('[data-moth="'+name+'"]').click()
        fields=p.locator('#field figure>svg')
        assert fields.count()==2 and all(e.get_attribute('viewBox')==expected for e in fields.all())
        assert fields.nth(0).locator('[data-separation=B]').get_attribute('transform')=='translate(0 0)'
        assert fields.nth(1).locator('[data-separation=B]').get_attribute('transform')=='translate(8.64 -2.88)'
    p.locator('[data-view=whole]').click()
    w=p.locator('#field figure svg').first.evaluate('svg=>svg.getScreenCTM().a')
    assert p.locator('#field figure>svg>rect[stroke-dasharray]').count()==2
    p.locator('[data-view=detail]').click()
    local=p.locator('#field figure svg').first.evaluate('svg=>svg.getScreenCTM().a')
    assert abs(local/w-8)<.02,(local/w)
    for width,height,label in [(1280,900,'desktop'),(390,844,'mobile')]:
        p.set_viewport_size({'width':width,'height':height});p.evaluate('window.scrollTo({top:0,behavior:"instant"})')
        svgs=p.locator('#field figure>svg')
        widths=[s.bounding_box()['width'] for s in svgs.all()]
        bar=p.locator('.local-scale span').first.bounding_box()['width']
        assert abs(widths[0]-widths[1])<1 and abs(bar/widths[0]-.2)<.005 and abs(svgs.first.bounding_box()['y']-svgs.last.bounding_box()['y'])<1
        assert p.evaluate('document.documentElement.scrollWidth<=window.innerWidth')
        summary[label]={'crop':svgs.first.get_attribute('viewBox'),'pane_width_px':widths[0],'5mm_bar_px':bar}
        p.screenshot(path=out/('v3-'+label+'-detail.png'))
    p.locator('[data-stage=pins]').click()
    assert p.locator('#inspection').is_hidden()
    b.close()
summary.update(zoom_ratio=local/w,precision_json=r,rejected_spacing=1.2731,export_unaffected_by_crop=True)
print(json.dumps(summary,ensure_ascii=False,indent=2))
