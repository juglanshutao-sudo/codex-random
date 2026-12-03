from PIL import Image
from random import Random
from math import sin, cos, sqrt
from pathlib import Path
import argparse

parser = argparse.ArgumentParser(description='Rebuild the original wood grain and two stone textures.')
parser.add_argument('out', type=Path, help='New output directory')
root = parser.parse_args().out
root.mkdir(parents=True, exist_ok=False)
rng=Random(154)
p=Image.new('RGB',(640,640)); data=p.load()
for y in range(640):
    for x in range(640):
        phase=y*.24+1.5*sin(x*.012+y*.004)+.48*cos(x*.023+y*.016)
        grain=.65*sin(phase)+.45*sin(phase*2.06)+.24*sin(phase*6.1)
        v=grain*4.5+rng.gauss(0,1.8)+2.7*sin(y*.013+x*.006)
        data[x,y]=tuple(max(0,min(255,round(base+d*v))) for base,d in ((182,1),(145,.94),(99,.76)))
p.save(root/'wood.webp',quality=89)
for tone in ['black','white']:
    p=Image.new('RGBA',(112,112))
    for y in range(112):
        for x in range(112):
            dx,dy=(x-55.6)/47,(y-55.8)/44
            dx+=.017*sin(dy*5.1); dy+=.019*cos(dx*3)
            radius=sqrt(dx*dx+dy*dy)
            opacity=min(1,max(0,(1-radius)*47))
            if opacity==0: continue
            normal=sqrt(max(0,1-radius**2))
            lighting=(-.33*dx-.55*dy+.80*normal)
            edge=max(0,(radius-.85)/.15)
            noise=rng.gauss(0,2.9)+2*sin(dx*13+dy*18)
            if tone=='black':
                bases=(44,49,45); v=lighting*21-edge*14+noise
            else:
                bases=(199,191,166); v=lighting*43-edge*15+noise
            rgb=[max(0,min(255,round(base+v))) for base in bases]
            p.putpixel((x,y),(*rgb,round(255*opacity)))
    p.save(root/(tone+'.webp'),lossless=True)
