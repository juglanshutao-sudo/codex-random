"""Recover the three plays from cut strokes and recto labels in the actual printed PDF."""
import argparse, hashlib, json, re
from pathlib import Path
import fitz
from PIL import Image, ImageDraw
ROOT=Path(__file__).resolve().parent.parent
MM=25.4/72

def color(stroke,rgb):
    return stroke and max(abs(x-y/255) for x,y in zip(stroke,rgb)) < .001

def vertices(drawing):
    seq=drawing['items']
    if len(seq)==1 and seq[0][0]=='re':
        r=seq[0][1]; return [r.tl,r.tr,r.br,r.bl]
    assert all(e[0]=='l' for e in seq),seq
    return [edge[1] for edge in seq]

def right_edge(poly,y):
    intersections=[]
    for (x,a),(xx,b) in zip(poly,poly[1:]+poly[:1]):
        if min(a,b)<=y<max(a,b):
            intersections.append(x+(xx-x)*(y-a)/(b-a))
    return max(intersections)

def close(value,target,tolerance=.18):
    assert abs(value-target)<=tolerance,(value,target,tolerance)

def inspect(pdf):
    pages=[];leaves={};thumbs=[];images=set()
    with fitz.open(pdf) as doc:
        assert len(doc)==4,len(doc)
        for i,page in enumerate(doc):
            dims=[round(x*MM,3) for x in page.rect.br];close(dims[0],210);close(dims[1],297)
            ds=page.get_drawings()
            cuts=[v for v in ds if color(v['color'],(140,56,80))]
            rules=[v for v in ds if color(v['color'],(19,58,60))]
            assert len(rules)==1;rule=rules[0]['rect'].width*MM;close(rule,50,.05)
            expect=list(range(i*8+1,i*8+9)) if i<3 else [0]
            assert len(cuts)==len(expect)
            ids=[]
            for pos,(cut,wanted) in enumerate(zip(cuts,expect)):
                r=cut['rect']
                assert page.rect.contains(r)
                close(r.x0*MM,8+99*(pos%2));close(r.y0*MM,18+65*(pos//2));close(r.height*MM,60)
                contents=page.get_text(clip=r)
                matches=re.findall(r'LEAF\s+(\d+)\s*\|\s*(\w+)\s+(\d+)',contents)
                assert len(matches)==1,contents
                number,track,frame=matches[0];number=int(number)
                assert number==wanted and number not in leaves
                close(r.width*MM,94 if number<24 else 86)
                poly=[((p.x-r.x0)*MM,(p.y-r.y0)*MM) for p in vertices(cut)]
                assert min(x for x,y in poly)>-.01 and max(y for x,y in poly)<=60.1
                leaves[number]=(track,int(frame),poly);ids.append(number)
                if number:
                    margin=1/MM
                    art=fitz.Rect(r.x0+8*margin,r.y0+6.4*margin,r.x0+84*margin,r.y0+50.74*margin)
                    pixels=page.get_pixmap(matrix=fitz.Matrix(2,2),clip=art)
                    assert len(set(pixels.samples[::257]))>15
                    images.add(hashlib.sha256(pixels.samples).hexdigest())
            pages.append({'sheet':i+1,'size_mm':dims,'leaves':ids,'rule_mm':round(rule,4)})
            pix=page.get_pixmap(matrix=fitz.Matrix(.55,.55),alpha=False)
            thumbs.append(Image.frombytes('RGB',(pix.width,pix.height),pix.samples))
    assert len(images)==24 and set(leaves)==set(range(25))
    results={}
    for track,centre in zip(('WATER','QUEUE','MOON'),(11,30,49)):
        n_samples=0
        for dy in range(-4,5):
            for x in (89,90,91):
                # Independent +/-1 mm of cut displacement and vertical registration.
                for cut_dx in (-1,0,1):
                    for cut_dy in (-1,0,1):
                        opened=[n+1 for n in sorted(leaves)
                                if right_edge(leaves[n][2],centre+dy+cut_dy)+cut_dx>=x]
                        read=[leaves[n][:2] for n in opened]
                        assert read==[(track,k) for k in range(1,9)],(x,dy,cut_dx,cut_dy,read)
                        n_samples+=1
        results[track]={'rectos':opened,'samples_including_cut_offsets':n_samples}
    w,h=thumbs[0].size
    contact=Image.new('RGB',(w*2+30,h*2+30),'#d2d7cd')
    for j,img in enumerate(thumbs): contact.paste(img,(10+(j%2)*(w+10),10+(j//2)*(h+10)))
    contact.save(ROOT/'evidence/imposition.png')
    return {'file':pdf.name,'pdf_sha256':hashlib.sha256(pdf.read_bytes()).hexdigest(),'pages':pages,
            'distinct_rendered_images':len(images),'tracks':results,'physical_handling':'untested'}

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('pdf',nargs='?',type=Path,default=ROOT/'thumbstage-a4.pdf')
    report=inspect(ap.parse_args().pdf)
    (ROOT/'evidence/print.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,ensure_ascii=False))
