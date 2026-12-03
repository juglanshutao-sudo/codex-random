"""Print an exported SVG at 100% and compare vector contour coordinates in millimetres."""
import argparse
import collections
import json
import math
import subprocess
import tempfile
import os
from pathlib import Path
import fitz


MM=72/25.4

def mm(v): return v/MM

def contours(page,score):
    drawings=page.get_drawings()
    # The reference artwork consists of 16 outer/inner shapes printed in three inks.
    # Match by ink and geometry; Qt/Skia can emit filled paths and strokes separately.
    palette={b['id']:tuple(int(b['color'][j:j+2],16)/255 for j in (1,3,5)) for b in score['batches']}
    palette['frame']=(184/255,201/255,193/255)
    by_color=collections.defaultdict(list)
    for d in drawings:
        color=d.get('color')
        if not color or len(color)!=3: continue
        for k,c in palette.items():
            if max(abs(x-y) for x,y in zip(c,color))<.006:
                box=tuple(mm(x) for x in d['rect'])
                # Collapsing the S/G partition yields one closed outer path per shape.
                if d['rect'].height>MM and d['rect'].width>MM:
                    segments=[]
                    for item in d['items']:
                        if item[0]=='l':segments.append(tuple((mm(pt.x),mm(pt.y)) for pt in item[1:3]))
                        if item[0]=='re':
                            r=item[1]
                            corners=[r.tl,r.tr,r.br,r.bl,r.tl]
                            segments.extend(((mm(u.x),mm(u.y)),(mm(v.x),mm(v.y))) for u,v in zip(corners,corners[1:]))
                    if not segments:raise AssertionError('unmeasured path '+k)
                    by_color[k].append((box,segments))
    return by_color

def ruler(page):
    candidates=[]
    for d in page.get_drawings():
        r=d['rect']
        if r.height<.025 and 40<r.width<160 and r.y0>page.rect.height*.55 and r.x0<70:
            candidates.append(mm(r.width))
    if len(candidates)!=1:raise AssertionError(('reference rule ambiguity',candidates))
    return candidates[0]


def geometry_delta(a,b):
    def dist(x,y):return max(abs(i-j) for i,j in zip(x,y))
    def segment_distance(p,line):
        (x,y),(u,v)=line
        dx,dy=u-x,v-y
        t=max(0,min(1,((p[0]-x)*dx+(p[1]-y)*dy)/(dx*dx+dy*dy))) if dx or dy else 0
        return math.hypot(p[0]-x-t*dx,p[1]-y-t*dy)
    def compare(left,right):
        box_delta=0;path_delta=0
        for box,segments in left:
            other,lines=min(right,key=lambda row:dist(box,row[0]))
            box_delta=max(box_delta,dist(box,other))
            for u,v in segments:
                # Check each edge at both endpoints and midpoint in physical page coordinates.
                for point in (u,((u[0]+v[0])/2,(u[1]+v[1])/2),v):
                    path_delta=max(path_delta,min(segment_distance(point,line) for line in lines))
        return box_delta,path_delta
    return tuple(map(max,zip(compare(a,b),compare(b,a))))

def run(bundle,dest):
    dest.mkdir(exist_ok=True,parents=True)
    score=json.loads((bundle/'score.json').read_text())
    with tempfile.TemporaryDirectory() as tmp:
        env=dict(os.environ,XDG_CONFIG_HOME=tmp,XDG_CACHE_HOME=tmp)
        proc=subprocess.run(['inkscape',str(bundle/'placement.svg'),'--export-type=pdf',
                            '--export-filename='+str((dest/'svg-print.pdf').resolve())],
                           capture_output=True,text=True,env=env)
        if proc.returncode:raise RuntimeError(proc.stderr)
    pdf=fitz.open(bundle/'kit.pdf'); printed=fitz.open(dest/'svg-print.pdf')
    size=printed[0].rect
    print('Inkscape at native size: page width × height mm',round(mm(size.width),4),round(mm(size.height),4))
    a,b=pdf[0],printed[0]
    values=[ruler(a),ruler(b)]
    print('50 mm ruler: source PDF / independently printed SVG',*(round(x,5) for x in values))
    ca,cb=contours(a,score),contours(b,score)
    passed=all(abs(x-50)<.1 for x in values) and len(printed)==1 and abs(mm(size.width)-210)<.1 and abs(mm(size.height)-297)<.1
    for key,A in ca.items():
        B=cb.get(key,[])
        bounds,curve=geometry_delta(A,B) if B else (math.inf,math.inf)
        print(key,'paths PDF / SVG',len(A),len(B),'max edge / contour sample error mm',round(bounds,5),round(curve,5))
        passed=passed and len(A)==len(B) and max(bounds,curve)<.1
    # All geometrical coordinates in a PDF use pt. No resizing/translation to make them overlap.
    from PIL import Image
    def view(p):
        pix=p.get_pixmap(matrix=fitz.Matrix(1.5,1.5),alpha=False)
        return Image.frombytes('RGB',(pix.width,pix.height),pix.samples).crop((60,212,825,911))
    x,y=view(a),view(b)
    comp=Image.new('RGB',(x.width*2,x.height),'white');comp.paste(x,(0,0));comp.paste(y,(x.width,0));comp.save(dest/'side-by-side.png')
    # Red represents one print and cyan the other; agreement appears dark.
    x=x.convert('L');y=y.convert('L');Image.merge('RGB',(x,y,y)).save(dest/'registration.png')
    print('registration', 'PASS' if passed else 'FAIL')
    return passed

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('bundle',type=Path);ap.add_argument('dest',type=Path)
    args=ap.parse_args();raise SystemExit(0 if run(args.bundle,args.dest) else 1)
