"""Check page boxes and measure the 100-mm calibration bar in PDF rasterizations."""
import json
from pathlib import Path
import re
import subprocess
from PIL import Image

root=Path(__file__).resolve().parents[2]
for folder in sorted((root/'demo').iterdir()):
    report=json.loads((folder/'report.json').read_text())
    w,h=report['paper_mm']
    info=subprocess.check_output(['pdfinfo',str(folder/'edition.pdf')],text=True)
    assert re.search(r'Pages:\s+2\b',info)
    box=re.search(r'Page size:\s+([\d.]+) x ([\d.]+) pts',info)
    box_mm=[float(v)*25.4/72 for v in box.groups()]
    assert max(abs(a-b) for a,b in zip(box_mm,[w,h])) <.01
    for i in (1,2):
        im=Image.open(folder/f'preview-{i}.png').convert('RGB')
        scale=100/25.4
        x0,x1=round(13*scale),round(113*scale)
        y=round((h-12)*scale)
        # Inspect the solid stroke row between the calibration bar's end caps.
        lengths=[]
        for yy in range(y-2,y+2):
            hits=[x for x in range(x0-4,x1+5) if max(im.getpixel((x,yy)))<155]
            if hits and max(hits)-min(hits) < len(hits)+2:
                lengths.append(max(hits)-min(hits))
        assert lengths
        measured=max(lengths)/scale
        assert abs(measured-100)<.5
        print(folder.name,i,'PDF mm',*(round(v,3) for v in box_mm),
              'PNG px',*im.size,'bar dark-pixel span mm',round(measured,3))
