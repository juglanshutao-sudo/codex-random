"""Independent geometric checks on the exported PDF, in physical units."""
from pathlib import Path
import json
import fitz

base=Path(__file__).resolve().parents[1]
design=json.loads((base/'samples/moss-spindle.plica.json').read_text())
mm=25.4/72
def radius(y):
    u=y/design['height']
    for (a,r),(b,s) in zip(design['profile'],design['profile'][1:]):
        if a<=u<=b:
            return r+(s-r)*(u-a)/(b-a)
    raise ValueError(y)
result=[]
with fitz.open(base/'samples/moss-spindle-A4.pdf') as doc:
    assert len(doc)==5
    for i,page in enumerate(doc):
        drawings=page.get_drawings()
        ruler=next(a['rect'] for a in drawings if a['type']=='s' and a['rect'].y0*mm>270)
        assert abs(ruler.width*mm-10)<.02
        if i==4:
            square=next(a['rect'] for a in drawings if a['type']=='s' and 49.98<a['rect'].width*mm<50.02)
            assert abs(square.height*mm-50)<.02
            result.append({'page':5,'ruler_mm':round(ruler.width*mm,4),'square_mm':[round(square.width*mm,4),round(square.height*mm,4)]})
            continue
        profile=next(a['rect'] for a in drawings if a['type']=='s' and a['rect'].height*mm>100)
        assert abs(profile.height*mm-design['height'])<.04
        row_count=0
        if i in (1,2):
            rects=[a['rect'] for a in drawings if a['type']=='f' and abs(a['rect'].height*mm-.8)<.02]
            expected=[design['pitch']*(j+.5) for j in range(100) if j%2==i-1 and design['pitch']*(j+.5)<=design['height']-1]
            assert len(expected)==len(rects)
            for rect,center in zip(rects,expected):
                start=(rect.y0-profile.y0)*mm
                end=(rect.y1-profile.y0)*mm
                assert abs((start+end)/2-center)<.05
                left=(rect.x0-profile.x0)*mm
                right=(rect.x1-profile.x0)*mm
                assert abs(left-2)<.02
                ys=[start,end]+[t*design['height'] for t,_ in design['profile'] if start<t*design['height']<end]
                assert right<=min(map(radius,ys))-1.47
            row_count=len(rects)
        result.append({'page':i+1,'page_mm':[round(v*mm,3) for v in (page.rect.width,page.rect.height)],'ruler_mm':round(ruler.width*mm,4),'profile_height_mm':round(profile.height*mm,4),'glue_bands':row_count})
print(json.dumps(result,indent=2))
