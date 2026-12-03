"""From a frozen project root: python /path/to/replay.py FRESH_OUTPUT_DIR"""
from pathlib import Path
from xml.etree import ElementTree as ET
import subprocess, sys, json, math, fitz
from playwright.sync_api import sync_playwright

out=Path(sys.argv[1]).resolve()
out.mkdir()
def cli(expected,*args):
    p=subprocess.run([sys.executable,'curl.py',*args],text=True,capture_output=True)
    print('$ python curl.py',*args,'exit',p.returncode, p.stdout+p.stderr)
    assert p.returncode==expected
cli(0,'new',out/'class.json')
cli(0,'set',out/'class.json','/parts/15/release','[9,9.2]',out/'edit.json')
cli(0,'export',out/'edit.json',out/'kit')
cli(0,'reopen',out/'kit')
score=json.loads((out/'edit.json').read_text())
plan=json.loads((out/'kit/plan.json').read_text())
part=score['parts'][-1];gold=next(b for b in score['batches'] if b['id']==part['batch'])
area=lambda diameter: math.pi/4*(diameter**2-gold['core_mm']**2)
group='open' if part['shape']=='scroll' else 'loose'
fill=max(z['length'][1]*gold['thickness'][1]/area(z['release'][0]) for z in gold['calibration'][group]['samples'])
expected=math.ceil(fill*area(9.2)/gold['thickness'][0]+part['glue_mm'])
print('edited O4 shape',part['shape'],'independent upper',expected,'planner',plan['parts'][-1]['cut_mm'])
assert expected==plan['parts'][-1]['cut_mm']
tally=[]
for b,g in plan['groups'].items():
    for stock in g['stocks']:
        cuts=stock['cuts']
        if not cuts: continue
        pos=score['trim_each_mm']
        for c in cuts:
            assert c['start_mm']==pos
            pos=c['end_mm']+score['kerf_mm']
            assert c['kerf_end_mm']==pos
            tally.append(c['unit'])
        assert pos+stock['remaining']+score['trim_each_mm']==stock['length_mm']
print('unique physical cuts',len(set(tally)), 'count',len(tally))
assert len(tally)==len(set(tally))==len(score['parts'])
cli(3,'check','examples/short-stock.json')
cli(4,'check','examples/tidal-garden.json','--limit','1')
cli(2,'set',out/'edit.json','/parts/0/x','-10',out/'invalid.json')
svg=(out/'kit/placement.svg').read_text()
print('SVG root', ET.fromstring(svg).attrib)
def ruler(page):
    # Locate the nominal 50 mm ruler by its original printed bottom-left endpoints.
    candidates=[]
    for draw in page.get_drawings():
        r=draw['rect']
        if r.height<.025 and 40<r.width<160 and r.y0>page.rect.height*.55 and r.x0<70:
            candidates.append(tuple(round(i,3) for i in (r.x0,r.y0,r.width*25.4/72)))
    return candidates
with fitz.open(out/'kit/kit.pdf') as pdf:
    print('original PDF ruler x/y in pt and length in mm',ruler(pdf[0]))
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p=b.new_page()
    p.set_content('<style>@page{size:A4;margin:0}body{margin:0}</style>'+svg[svg.index('<svg'):])
    size=p.locator('svg').first.bounding_box()
    print('SVG nominal width,height CSS in mm', round(size['width']*25.4/96,3),round(size['height']*25.4/96,3))
    p.pdf(path=out/'svg-print.pdf',prefer_css_page_size=True,print_background=True)
    b.close()
with fitz.open(out/'svg-print.pdf') as pdf:
    print('SVG actual print ruler x/y in pt and length in mm',ruler(pdf[0]))
    pdf[0].get_pixmap(matrix=fitz.Matrix(.8,.8)).save(out/'svg-print.png')
(out/'kit/cuts.csv').write_bytes((out/'kit/cuts.csv').read_bytes()+b'X')
cli(2,'reopen',out/'kit')
