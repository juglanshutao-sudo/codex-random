"""Author the relief drawings for The Last Window using only original geometry."""
import base64
import gzip
import json
import math
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
W, H = 192, 108


def roof(d, x, y, width, floors, pitch=2):
    d.polygon([(x-3,y),(x+width//2,y-pitch),(x+width+3,y),(x+width+3,y+3),(x-3,y+3)], fill=184)
    d.rectangle((x,y+4,x+width,H),fill=157)
    for yy in range(y+8, min(H,y+8+floors*10), 10):
        d.line((x,yy-2,x+width,yy-2),fill=105)
        for xx in range(x+4,x+width-2,8):
            d.rectangle((xx, yy, xx+3,yy+5),fill=213)
            d.line((xx+1, yy+1, xx+1, yy+4),fill=103)


def bird(d, x, y, spread, tone):
    d.polygon([(x-11,y-spread),(x-6,y-spread+1),(x,y-1),(x+7,y-spread-2),(x+13,y-spread-1),(x+8,y-spread+1),(x+2,y+2),(x,y+4),(x-4,y),(x-8,y-spread+3)],fill=tone)


def plate(shot, beat):
    im = Image.new('L',(W,H))
    d = ImageDraw.Draw(im)
    for y in range(H):
        d.line((0,y,W,y),fill=int(100 - y*.72))
    if shot == 0:
        # Low mist, a flattened full moon and two depths of city roofs.
        d.ellipse((112-beat,8,145-beat,41),fill=3)
        for i in range(12):
            x = i*17-6
            top = 61 + round(5*math.sin(i*1.7))
            d.rectangle((x,top,x+13,H),fill=90)
            d.line((x+3,top-2,x+9,top-2),fill=82,width=2)
        for spec in [(-7,54,35,4,7),(26,67,28,3,2),(56,57,29,4,6),(90,47,41,5,10),(136,67,26,3,5),(168,59,30,4,3)]:
            roof(d,*spec)
        d.rectangle((96,34,101,47),fill=195)
        d.rectangle((115,52,125,67),fill=5)
        d.line((120,52,120,67), fill=110)
        d.line((114,68,127,68),fill=208,width=2)
        for x in [12,74,162]:
            d.line((x,48,x,75),fill=210,width=1)
        for x in range(W):
            y=round(44+11*math.sin(math.pi*(x-12)/149))
            d.point((x,y),fill=167)
    elif shot == 1:
        # Repeated upright shutter pins and broad uninterrupted low wells.
        d.rectangle((0,0,W,H),fill=122)
        for y in range(0,H,8):
            d.line((0,y,W,y),fill=95)
            for x in range(-12 if y%16 else 0,W,24):
                d.line((x,y,x,y+8),fill=99)
        d.rectangle((28,7,166,103),fill=204)
        d.rectangle((33,11,161,97),fill=66)
        d.rectangle((39,16,156,92),fill=7)
        d.ellipse((108,21,131,44),fill=0)
        for x in [42,63,84,105,126,147]:
            d.rectangle((x,17,x+2,91),fill=247)
        d.rectangle((37,61,156,63),fill=172)
        d.polygon([(23,98),(167,98),(177,103),(174,106),(21,106)],fill=202)
        bird(d,120,48,5,129)
    else:
        for i in range(11):
            x=i*20-4
            y=84+round(7*math.sin(i*1.9))
            d.rectangle((x,y,x+17,H),fill=110)
        roof(d,-6,84,48,2,7); roof(d,43,95,44,1,3); roof(d,142,90,53,2,5)
        d.ellipse((105,13,149,57),fill=4)
        for x in range(W):
            yy=round(68+10*math.sin(x*math.pi/W))
            d.point((x,yy),fill=185)
        bird(d,72+beat*14,67-beat*8,4+(beat%2)*5,226)
    # Dark drawing pushes pins further forward. Fine alternating rows retain engraving.
    pixels=im.load()
    return bytes(max(0,min(255,round(pixels[x,y]*(.85+.15*((x+y)%2))))) for y in range(H) for x in range(W))


def author():
    relief=[]
    for frame, shot, beat, blend in [(0,0,0,'linear'),(40,0,3,'hold'),(48,1,0,'hold'),(96,2,0,'hold'),(104,2,1,'hold'),(112,2,2,'hold'),(120,2,3,'hold'),(128,2,4,'hold'),(136,2,5,'hold')]:
        relief.append(dict(frame=frame, blend=blend, pins=base64.b64encode(plate(shot,beat)).decode()))
    return dict(format='dusk-pins/1', title='The Last Window', width=W,height=H,fps=12,frames=144,
        shots=[dict(frame=0,title='The roofs',note='One room is still awake.'),dict(frame=48,title='The shutters',note='The lamp crosses the sill. The pins hold still.'),dict(frame=96,title='The departure',note='A bird lifts off the wire.')],
        relief=relief, lights=[dict(frame=f,tilt=t) for f,t in [(0,33),(35,41),(47,41),(48,-64),(72,23),(95,64),(96,38),(143,27)]])


if __name__=='__main__':
    data=json.dumps(author(),separators=(',',':'))+'\n'
    (ROOT/'examples/the-last-window.json').write_text(data)
    packed=base64.b64encode(gzip.compress(data.encode(),mtime=0)).decode()
    (ROOT/'original.js').write_text('const originalSceneGzip = '+json.dumps(packed)+';\n')
