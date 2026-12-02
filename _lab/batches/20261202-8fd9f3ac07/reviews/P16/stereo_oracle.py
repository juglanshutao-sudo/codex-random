"""Run in the reviewed project. Pillow, PyMuPDF and Poppler are independent readers."""
from pathlib import Path
from tempfile import TemporaryDirectory
import sys, json, subprocess, struct
from PIL import Image
import pymupdf as mupdf

def call(*args):
    return subprocess.run([sys.executable,'-B','stereofold.py',*args],capture_output=True)

with TemporaryDirectory() as td:
    f=Path(td); w,h=180,24
    source=f/'steps.pgm'
    data=bytearray()
    rows=[]
    for y in range(h):
        row=[(63+y%5)<=x<(110-y%7) for x in range(w)]
        rows.append(row)
        for light in row:
            data.extend(struct.pack('>H',65025 if light else 0))
    source.write_bytes(f'P5\n{w} {h}\n65025\n'.encode()+data)
    args=['--dpi','25.4','--eye-mm','60','--view-mm','300','--near-mm','150','--far-mm','300','--palette','ink','--title','Review step']
    for dest,seed in [('first','27'),('repeat','27'),('second','88')]:
        result=call('render',source,f/dest,*args,'--seed',seed)
        assert result.returncode==0,result.stderr
    for file in ['art.png','sheet.pdf']:
        assert (f/'first'/file).read_bytes()==(f/'repeat'/file).read_bytes()
    first=Image.open(f/'first/art.png').convert('RGB')
    second=Image.open(f/'second/art.png').convert('RGB')
    assert first.tobytes()!=second.tobytes()
    visible=hidden=clipped=0
    for y,depth in enumerate(rows):
        # At 25.4dpi each dot spans 1mm. Far 60*300/600=30, near 60*150/450=20.
        # The vertical walls hide 5 far centers on each side. No near center is hidden.
        edge_l,edge_r=depth.index(True),w-depth[::-1].index(True)
        for x,near in enumerate(depth):
            s=20 if near else 30
            a,b=x-s//2,x+s//2
            if not 0<=a<b<w:
                clipped+=1; continue
            if edge_l-5<=x<edge_l or edge_r<=x<edge_r+5:
                hidden+=1; continue
            visible+=1
            assert first.getpixel((a,y))==first.getpixel((b,y)) and second.getpixel((a,y))==second.getpixel((b,y))
    metrics=json.loads(call('verify',f/'first').stdout)
    assert (visible,hidden,clipped)==tuple(metrics[k] for k in ('visible_pairs','hidden_centers','clipped_centers'))
    print('visible/hidden/clipped',visible,hidden,clipped,'shifts',metrics['actual_shifts_px'],'seeds 27=27,27!=88')
    stripes=Image.new('RGB',(w,h))
    stripes.putdata([(255,255,255) if x%2 else (0,0,0) for y in range(h) for x in range(w)])
    stripes.save(f/'stripes.png')
    invisible=first.convert('RGBA')
    invisible.putalpha(0)
    invisible.save(f/'invisible.png')
    for name in ('stripes','invisible'):
        result=call('verify',f/'first','--art',f/(name+'.png'))
        vals=json.loads(result.stdout) if result.stdout.strip().startswith(b'{') else {}
        print(name,'exit',result.returncode,'agreement',vals.get('agreement'),'off-by-one',vals.get('control_agreement'))
    p=mupdf.open('examples/pelagic-bell/sheet.pdf')[0]
    mm=25.4/72
    info=p.get_image_info()[0]
    art=mupdf.Rect(info['bbox'])
    drawings=p.get_drawings()
    guide=[d['rect'] for d in drawings if d['type']=='f' and 2<d['rect'].width*mm<2.5 and 2<d['rect'].height*mm<2.5]
    cal=[d['rect'] for d in drawings if abs(d['rect'].width*mm-25)<.01 and d['rect'].height<.01]
    assert len(guide)==2 and len(cal)==1
    vals=[p.rect.width*mm,p.rect.height*mm,art.width*mm,art.height*mm,(guide[1].x0-guide[0].x0)*mm,cal[0].width*mm]
    for measured,known in zip(vals,[210,148,177.8,83.82,24.13,25.0]):
        assert abs(measured-known)<.01
    print('demo PDF page/image/guides/ruler mm',*[round(v,4) for v in vals])
