"""Read PDF path coordinates, reconstruct physical positions across A4 tiles, measure tick spacing."""
import argparse
from collections import Counter
from io import BytesIO
import json
import math
from pathlib import Path
import subprocess
import fitz

ROOT=Path(__file__).resolve().parents[1]
MM=25.4/72

def inspect_pdf(data,side,width,offset):
    pdf=fitz.open(stream=data,filetype='pdf')
    expected_pitch=math.sqrt(2)*width*25.4
    n=math.floor((side-.25)/math.sqrt(2)/width)
    end=n*expected_pitch
    exp_pages=max(1,math.ceil((end-10)/220-1e-9))
    assert len(pdf)==exp_pages
    targets={'L':[],'R':[]}
    residual=[]
    for j,page in enumerate(pdf):
        assert abs(page.rect.width*MM-297)<.001 and abs(page.rect.height*MM-210)<.001
        paths=[(a.x*MM,a.y*MM,b.x*MM,b.y*MM) for path in page.get_drawings()
               for op,*coords in path['items'] if op=='l' for a,b in [coords]]
        def segment(q,tol=.001): return any(max(abs(a-b) for a,b in zip(p,q))<tol for p in paths)
        assert segment((23,173,73,173)) and segment((93,161,93,181))
        assert '50 mm' in page.get_text() and '20 mm' in page.get_text()
        words=page.get_text('words')
        for track,y in [('L',90),('R',130)]:
            marks=[p[0] for p in paths if abs(p[1]-(y-4))<.001 and abs(p[3]-(y+2))<.001 and abs(p[0]-p[2])<.001]
            for x in marks:
                g=(x-23)+220*j;i=round(g/expected_pitch)
                residual.append(abs(g-i*expected_pitch))
                targets[track].append(i)
                local=[w[4] for w in words if abs(w[0]*MM-(x-1))<.05 and (y-11)<w[1]*MM<y+10]
                assert track+str(i) in local,(track,i,local)
                mate=i+offset if track=='R' else i-offset
                partner=('L' if track=='R' else 'R')+str(mate) if abs(offset)<n and 0<=mate<=n else 'FREE'
                assert partner in local,(partner,local)
            # Two 10-mm-apart registration crosses suffice to set translation and angle.
            for g in ([220*j,220*j+10] if j>0 else [])+([220*(j+1),220*(j+1)+10] if j+1<len(pdf) else []):
                x=23+g-220*j
                assert segment((x-1.8,y-11,x+1.8,y-11))
                assert segment((x,y-12.8,x,y-9.2))
    for values in targets.values():
        assert sorted(set(values))==list(range(n+1))
    assert max(residual)<.001
    return dict(pages=len(pdf),pitch_mm=round(expected_pitch,6),max_error_mm=round(max(residual),7),marks_per_side=n+1,
                repeated_overlap_marks=dict(Counter(i for i in targets['L'] if targets['L'].count(i)>1)))

def generate(side,width,offset,unit):
    fac=1 if unit=='in' else 2.54
    arg=dict(side=side*fac,width=width*fac,seam=.25*fac,offset=offset,unit=unit)
    cmd="const a=JSON.parse(process.argv[1]);process.stdout.write(require('./ruler.js').make(require('./model.js')(a),a.unit));"
    return subprocess.check_output(['node','-e',cmd,json.dumps(arg)],cwd=ROOT)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--pdf',type=Path,default=ROOT/'demo/satomi-ruler-a4.pdf')
    args=parser.parse_args()
    results={}
    for side,width,offset,unit in [(18,2.25,1,'in'),(18,2.25,-2,'cm'),(18,2.25,0,'in'),(24,.375,-3,'in'),(8,1,8,'in')]:
        pdf=generate(side,width,offset,unit)
        if (side,width,offset,unit)==(18,2.25,1,'in'):
            assert pdf==args.pdf.read_bytes()
        results[f'{side} in square / {width} in / offset {offset} / input {unit}']=inspect_pdf(pdf,side,width,offset)
    print(json.dumps(results,indent=2))
