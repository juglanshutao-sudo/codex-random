"""Check scale, grayscale ink, two-frame releases and deliberate miscollation in the PDF."""
from pathlib import Path
import re,json,hashlib
from PIL import Image
import fitz
from printproof import ROOT,MM,vertices,right_edge,color,close

def inspect():
    pdf=ROOT/'thumbstage-sample-a4.pdf'
    with fitz.open(pdf) as doc:
        assert len(doc)==1
        page=doc[0]
        dims=[round(x*MM,3) for x in page.rect.br];close(dims[0],210);close(dims[1],297)
        drawings=page.get_drawings()
        rules=[v for v in drawings if color(v['color'],(34,34,34))]
        assert len(rules)==1;rule=rules[0]['rect'].width*MM;close(rule,50,.05)
        cuts=[v for v in drawings if color(v['color'],(52,52,52))]
        assert len(cuts)==7
        decoded={}
        for i,cut in enumerate(cuts):
            r=cut['rect'];close(r.x0*MM,8+99*(i%2));close(r.y0*MM,18+65*(i//2))
            close(r.height*MM,60);close(r.width*MM,94 if i<6 else 86)
            text=page.get_text(clip=r)
            match=re.search(r'LEAF\s+(\d+)\s*\|\s*(\w+)\s+(\d+)',text)
            assert match and int(match[1])==i
            poly=[((p.x-r.x0)*MM,(p.y-r.y0)*MM) for p in vertices(cut)]
            decoded[i]=(poly,match[2],int(match[3]))
        pix=page.get_pixmap(matrix=fitz.Matrix(1,1),alpha=False)
        im=Image.frombytes('RGB',(pix.width,pix.height),pix.samples)
        pixels = list(zip(pix.samples[0::3],pix.samples[1::3],pix.samples[2::3]))
        non_gray=sum(1 for r,g,b in pixels if max(r,g,b)-min(r,g,b)>1)
        assert non_gray==0,non_gray
        marks=sum(1 for r,g,b in pixels if r<230)/len(pixels)
        assert marks<.09,marks
        im.save(ROOT/'evidence/sample-sheet.png')
    results=[]
    for k,(track,y) in enumerate(zip(('WATER','QUEUE','MOON'),(11,30,49))):
        normal=list(range(7));swapped=[0,2,1,3,4,5,6]
        for stack in (normal,swapped):
            for dy in range(-4,5):
                for dx in (-1,0,1):
                    for ey in (-1,0,1):
                        for ex in (-1,0,1):
                            opens=[stack[i+1] for i,n in enumerate(stack[:-1])
                                   if right_edge(decoded[n][0],y+dy+ey)+ex>=90+dx]
                            expected=[k+1,k+4] if stack==normal else [[2,4],[3,5],[1,6]][k]
                            assert opens==expected,(stack,y,opens,expected)
                            if stack==normal:
                                assert [decoded[n][1:] for n in opens]==[(track,1),(track,2)]
            results.append({'grip_mm':y,'order':stack,'seen':opens,'samples':243})
    return {'pages':1,'size_mm':dims,'rule_mm':round(rule,4),'leaves':list(decoded),'non_gray_pixels':non_gray,
        'marked_pixel_fraction_at_72dpi':round(marks,4),'geometry':results,
        'pdf_sha256':hashlib.sha256(pdf.read_bytes()).hexdigest(),'physical_handling':'untested'}
if __name__=='__main__':
    data=inspect();(ROOT/'evidence/sample-print.json').write_text(json.dumps(data,indent=2)+'\n');print(json.dumps(data))
