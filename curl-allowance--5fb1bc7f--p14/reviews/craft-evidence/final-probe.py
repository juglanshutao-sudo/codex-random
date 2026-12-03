"""Run from a frozen project directory with a fresh output path."""
import argparse,copy,hashlib,json,subprocess,sys,fitz
from pathlib import Path
import numpy as np
from scipy.ndimage import distance_transform_edt
from PIL import Image
from playwright.sync_api import sync_playwright

out=Path(sys.argv[1]).resolve();out.mkdir()
def read(p):return json.loads(p.read_text())
def save(p,obj):p.write_text(json.dumps(obj,ensure_ascii=False))
def run(*args,code=0):
    result=subprocess.run([sys.executable,'curl.py',*args],text=True,capture_output=True)
    print('curl.py',*args,'rc',result.returncode,(result.stdout+result.stderr).splitlines()[-1])
    assert result.returncode==code
kit=out/'kit'
run('export','examples/tidal-garden.json',kit)
original={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in kit.iterdir()}
run('trial-sheet',kit,out/'trial.json')
log=read(out/'trial.json'); score=read(kit/'score.json');plan=read(kit/'plan.json')
log.update(origin='simulated',operator='Independent digital review',source='Synthetic boundary readings',date='2026-12-03')
p=plan['parts'][0];target=score['parts'][0]['release'];res=p['cut_mm']
tests=[
 ('RepA',(p['length_low_mm']+p['length_high_mm'])/2,target[0],'within'),
 ('RepB',res+3,target[1],'above'),
 ('RepC',p['length_low_mm']-2,target[0],'below'),
 ('RepD',res+12,target[1]+1,'target_missed'),
 ('RepE',None,None,'pending')]
log['observations']=[dict(id=k,part=p['id'],blank_mm=res+20,trim_mm=round(res+20-u,5) if u is not None else None,release_mm=d) for k,u,d,_ in tests]
save(out/'trial.json',log);run('trial-report',kit,out/'trial.json',out/'report.json')
report=read(out/'report.json')
assert [r['result'] for r in report['observations']]==[t[-1] for t in tests]
g=report['groups'][p['batch']];print('independent groups',g)
assert (g['entered'],g['eligible'],g['within'],g['below'],g['above'],g['pending'],g['target_missed'],g['extra_needed'],g['max_extra_mm'])==(5,3,1,1,1,1,1,1,3)
assert report['session']['origin']=='simulated'
for name,change in [('mixed',{'plan_sha256':'0'*64}),('partial',{'observations':[dict(log['observations'][0],trim_mm=None)]})]:
    save(out/(name+'.json'),dict(log,**change))
    run('trial-report',kit,out/(name+'.json'),out/(name+'-report.json'),code=2)
assert original=={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in kit.iterdir()}
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=b.new_page(); svg=(kit/'placement.svg').read_text()
    page.set_content('<style>@page{size:A4;margin:0}body{margin:0}</style>'+svg[svg.index('<svg'):])
    page.pdf(path=out/'print.pdf',prefer_css_page_size=True,print_background=True);b.close()
source=fitz.open(kit/'kit.pdf');export=fitz.open(out/'print.pdf')
for dpi in [300,400]:
    def rgb(doc):
        pix=doc[0].get_pixmap(dpi=dpi,clip=fitz.Rect(*(v*72/25.4 for v in (15,50,195,214))),alpha=False)
        return np.frombuffer(pix.samples,dtype=np.uint8).reshape(pix.height,pix.width,3)
    a,b=rgb(source),rgb(export);print('dpi/frame',dpi,a.shape,b.shape)
    for batch in score['batches']:
        rgbv=[int(batch['color'][j:j+2],16) for j in (1,3,5)]
        # Restrict to the declared placement of the artwork. The figure caption
        # at the frame corner has a similarly coloured ink on antialiased text.
        roi=np.zeros(a.shape[:2],dtype=bool)
        for piece in score['parts']:
            if piece['batch']!=batch['id']:continue
            x=(piece['x']+2)*dpi/25.4;y=(piece['y']+2)*dpi/25.4
            rad=(max(piece['w'],piece['h'])/2+1)*dpi/25.4
            roi[int(y-rad):int(y+rad)+1,int(x-rad):int(x+rad)+1]=True
        def mask(t):return (abs(t.astype(np.int16)-rgbv).max(axis=2)<10)&roi
        u,v=mask(a),mask(b)
        assert u.sum()>100 and v.sum()>100
        # Full colour strokes, on the same paper-coordinate crop, without alignment.
        worst=max(distance_transform_edt(~u)[v].max(),distance_transform_edt(~v)[u].max())*25.4/dpi
        iou=(u&v).sum()/(u|v).sum()
        print(batch['id'],'coloured contour IoU',round(iou,4),'furthest core pixel mm',round(worst,4))
        assert worst<.24 and iou>.75
    if dpi==300:
        ga=Image.fromarray(a).convert('L');gb=Image.fromarray(b).convert('L')
        merged=Image.merge('RGB',(ga,gb,gb));merged.thumbnail((550,550));merged.save(out/'overlay.png')
