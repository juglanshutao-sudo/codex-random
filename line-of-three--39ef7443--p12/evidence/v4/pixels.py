"""Compare rendered numeral silhouettes at the original physical placements."""
from pathlib import Path
import xml.etree.ElementTree as ET
import subprocess
from tempfile import TemporaryDirectory
from PIL import Image

here=Path(__file__).resolve().parent
root=here.parents[1]
n='{http://www.w3.org/2000/svg}'
c=ET.parse(root/'demo/ink/plate.svg').find(f".//{n}g[@id='ruler-C']")
labels={t.text:t for t in c.iter(n+'text')}
scale=360/25.4
def ink(file,digit):
    el=labels[digit]
    x,y=float(el.get('x'))*scale,float(el.get('y'))*scale
    image=Image.open(file).convert('RGB')
    points={(px,py) for px in range(round(x)-2,round(x+4.6*scale))
            for py in range(round(y-3.0*scale),round(y+.2*scale))
            if max(image.getpixel((px,py)))<180}
    assert len(points)>15
    left=min(x for x,y in points)
    top=min(y for x,y in points)
    return {(x-left,y-top) for x,y in points}
def difference(a,b):
    return min(len(a.symmetric_difference({(x+dx,y+dy) for x,y in b}))
               for dx in (-1,0,1) for dy in (-1,0,1))
with TemporaryDirectory() as tmp:
    folder=Path(tmp)
    for pdf,dest in ((root/'demo/ink/edition.pdf','original'),(here/'swapped.pdf','swapped')):
        subprocess.run(['pdftoppm','-f','1','-l','1','-singlefile','-r','360','-png',
                        str(pdf),str(folder/dest)],check=True)
    templates={v:ink(folder/'original.png',v) for v in ('20','30')}
    for location,expected in [('20','30'),('30','20')]:
        edited=ink(folder/'swapped.png',location)
        distances={val:difference(edited,template) for val,template in templates.items()}
        print('original position',location,'edited ink differences',distances)
        assert distances[expected]<distances[location]
