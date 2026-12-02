"""Verify actual browser PDF vector crop marks and ruler, independent of the SVG DOM."""
from pathlib import Path
import json
import fitz
p=Path(__file__).resolve().parent/'evidence'
mm=lambda pt:pt*25.4/72
results=[]
for name in ('estuary-a4.pdf','blank-a4.pdf'):
    with fitz.open(p/name) as doc:
        assert len(doc)==1
        page=doc[0]
        paths=page.get_drawings()
        crop=[line for line in paths if len(line['items'])==8 and line['type']=='s' and 0.40<line['width']<0.51]
        assert len(crop)==6
        dims=[]
        for path in crop:
            segments=path['items']
            xs=[b.x for tag,b,c in segments if abs(c.x-b.x)<0.001]
            ys=[b.y for tag,b,c in segments if abs(c.y-b.y)<0.001]
            width,height=mm(max(xs)-min(xs)),mm(max(ys)-min(ys))
            assert abs(width-50)<.05 and abs(height-72)<.05
            dims.append([round(width,4),round(height,4)])
        ruler=[path for path in paths if path['type']=='s' and len(path['items'])==3 and path['rect'].y0>800 and 49<mm(path['rect'].width)<51]
        assert len(ruler)==1 and abs(mm(ruler[0]['rect'].width)-50)<.05
        results.append(dict(file=name,media_box_mm=[round(mm(page.rect.width),3),round(mm(page.rect.height),3)],crop_mm=dims,scale_bar_mm=round(mm(ruler[0]['rect'].width),4)))
print(json.dumps(results,indent=2))
