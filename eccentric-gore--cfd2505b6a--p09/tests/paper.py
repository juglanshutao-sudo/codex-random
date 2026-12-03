"""Read Chromium PDF marks and recover the assembled rim vertices in physical mm.

Only visible portions of a stroked rim inside its PDF clipping rectangle count.
Reference lengths come from job inputs. This verifier does not load the JS/SVG.
"""
import json
import math
import re
import tempfile
from collections import defaultdict
from pathlib import Path

import fitz
from PIL import Image

MM = 25.4/72

def rgb(path):
    return tuple(round(c*255) for c in path.get('color') or ())

def xy(point):
    return complex(point.x,point.y)*MM

def portion(a,b,box):
    """Visible parameter interval on the closed segment a→b, in PDF points."""
    lo,hi=0.,1.
    for start,end,left,right in [(a.x,b.x,box.x0,box.x1),(a.y,b.y,box.y0,box.y1)]:
        if end==start:
            if not left<=start<=right:
                return None
        else:
            t,u=sorted(((left-start)/(end-start),(right-start)/(end-start)))
            lo,hi=max(lo,t),min(hi,u)
    return (lo,hi) if lo<=hi else None

def inspect(pdf,job):
    p=json.loads(Path(job).read_text())['params']
    n=p['n']
    chords=[D*math.sin(math.pi/n) for D in [p['D'],p['d']]]
    assert abs(chords[0]-chords[1])>1, 'These audit cases have distinct rims'
    nodemap={}
    vertices=defaultdict(list)
    intervals=defaultdict(list)
    register_error=calibration_error=0.
    ink_margin=float('inf')
    found_ids=set()
    sheet_locations=set()
    with fitz.open(pdf) as pages:
        for index,page in enumerate(pages):
            caption=page.get_text().splitlines()[0]
            ident=re.search(r'EG-[A-F0-9]{8}-[A-F0-9]{8}',caption).group()
            found_ids.add(ident)
            row,col,rows,cols=map(int,re.search(r'(\d+) 行 (\d+) 列 / 共 (\d+) 行 (\d+) 列',caption).groups())
            assert (row,col) not in sheet_locations and len(pages)==rows*cols
            sheet_locations.add((row,col))
            drawings=page.get_drawings(extended=True)
            marks=[d for d in drawings if rgb(d)==(82,82,82)]
            names=[word for word in page.get_text('words') if re.fullmatch(r'P\d+-\d+',word[4])]
            assert len(marks)==len(names)==4
            local={}
            for mark in marks:
                horizontal,vertical=mark['items']
                center=fitz.Point(vertical[1].x,horizontal[1].y)
                label=min(names,key=lambda word:math.dist(center,((word[0]+word[2])/2,(word[1]+word[3])/2)))
                local[label[4]]=xy(center)
            expected={f'P{r}-{c}' for r in (row,row+1) for c in (col,col+1)}
            assert set(local)==expected
            known=set(local)&set(nodemap)
            if index:
                assert len(known)>=2
                move=sum(nodemap[k]-local[k] for k in known)/len(known)
                register_error=max(register_error,max(abs(nodemap[k]-local[k]-move) for k in known))
            else:
                move=-local['P1-1']
            nodemap.update({k:v+move for k,v in local.items()})
            for d in drawings:
                if rgb(d)==(19,29,38):
                    lengths=[abs(xy(b)-xy(a)) for _,a,b in d['items']]
                    calibration_error=max(calibration_error,abs(lengths[0]-10),abs(lengths[1]-50))
                    break
            else:
                raise AssertionError('missing printed calibration')
            clip=None
            for d in drawings:
                if d['type']=='clip':
                    clip=d['scissor']
                if rgb(d)!=(19,28,32) or len(d['items'])!=n:
                    continue
                assert clip and abs(clip.width*MM-190)<.3 and abs(clip.height*MM-250)<.3
                first=d['items'][0]
                chord=abs(xy(first[1])-xy(first[2]))
                ring=min(range(2),key=lambda k:abs(chord-chords[k]))
                for k,(_,a,b) in enumerate(d['items']):
                    seen=portion(a,b,clip)
                    if seen is None:
                        continue
                    intervals[ring,k].append(seen)
                    if seen[0]==0:
                        vertices[ring,k].append(xy(a)+move)
                    if seen[1]==1:
                        vertices[ring,k+1].append(xy(b)+move)
            # Use actual page ink, including its footer/header and registration marks.
            pix=page.get_pixmap(colorspace=fitz.csGRAY,alpha=False)
            mask=Image.frombytes('L',(pix.width,pix.height),pix.samples).point(lambda v:255 if v<190 else 0)
            x0,y0,x1,y1=mask.getbbox()
            ink_margin=min(ink_margin,min(x0,y0,pix.width-x1,pix.height-y1)*MM)
        page_count=len(pages)
    assert len(found_ids)==1, "mixed work orders"
    assert calibration_error<.06, "printed ruler out of tolerance"
    assert register_error<.1, "registration failed"
    assert ink_margin>8, "mark outside minimum print margin"
    for ring in range(2):
        for i in range(n):
            covered=0.
            for start,end in sorted(intervals[ring,i]):
                assert start<=covered+1e-6,(ring,i,covered,start)
                covered=max(covered,end)
            assert covered==1.,(ring,i,covered)
    actual={}
    for key,samples in vertices.items():
        actual[key]=sum(samples)/len(samples)
        assert max(abs(actual[key]-v) for v in samples)<.12
    rings={}
    for k in range(2):
        radius=(p['D'] if k==0 else p['d'])/2
        for i in range(n+1):
            angle=math.radians(p['angle']+360*i/n)
            rings[k,i]=(k*p['dx']+radius*math.cos(angle),k*p['dy']+radius*math.sin(angle),k*p['h'])
    errors=[]
    for i in range(n):
        for a,b,c in [((0,i),(0,i+1),(1,i)),((1,i),(1,i+1),(0,i+1))]:
            for v,w in [(a,b),(b,c),(c,a)]:
                true=math.dist(rings[v],rings[w])
                errors.append(abs(abs(actual[v]-actual[w])-true))
    assert max(errors)<.15
    return dict(file=str(pdf),job=found_ids.pop(),pages=page_count,paper_vertices=len(actual),
                paper_triangle_edges=len(errors),rim_segments_fully_covered=2*n,
                max_edge_error_mm=round(max(errors),6),max_join_error_mm=round(register_error,6),
                max_scale_error_mm=round(calibration_error,6),minimum_ink_margin_mm=round(ink_margin,3))

def reject_scaled_copy():
    # Apply a print-driver-like fit of 98% to every real PDF page and retry the audit.
    with tempfile.TemporaryDirectory() as temp:
        path=Path(temp)/'scaled.pdf'
        with fitz.open('examples/flush-a4.pdf') as original, fitz.open() as changed:
            for i,source in enumerate(original):
                rect=source.rect
                target=changed.new_page(width=rect.width,height=rect.height)
                inner=rect+fitz.Rect(rect.width*.01,rect.height*.01,-rect.width*.01,-rect.height*.01)
                target.show_pdf_page(inner,original,i)
            changed.save(path)
        try:
            inspect(path,'examples/flush.json')
        except AssertionError:
            return {'scale':0.98,'rejected':True}
    raise AssertionError('altered scale accepted')

if __name__=='__main__':
    reports=[inspect('examples/flush-a4.pdf','examples/flush.json'),
             inspect('evidence/quarter-turn-a4.pdf','examples/quarter-turn.json')]
    print(json.dumps(dict(real_pdfs=reports,negative_print_driver_fit=reject_scaled_copy()),indent=2))
