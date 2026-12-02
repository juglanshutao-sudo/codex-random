"""Draw six registered, original harbour prints and the portable show."""
from pathlib import Path
import json
import math
import random
import numpy as np
from PIL import Image, ImageDraw, ImageColor

ROOT = Path(__file__).resolve().parents[1]/"demo"
W,H = 864,540
PALETTES = [
    # sky high, sky low, sun, far hills, sea, lit water, shadow, paper
    ("899b8c","f0dbb2","e6a65e","9d9e89","9ca393","ded0ad","273f42","f0debd"),
    ("c2b29c","eed1a1","e78148","a89980","8a9b8f","d5be90","303e3e","efcb95"),
    ("9d9993","f4b885","e8633b","998c81","78908b","d6a784","353e42","fad09c"),
    ("827b8f","dc9e83","ed7545","827e86","657d84","c89983","303944","ebbc99"),
    ("59687d","b08684","e5ad74","697487","526b77","ab9290","293441","d3b09a"),
    ("2d445b","788091","ebd1a0","52677b","38566a","91a3a4","202f43","d3c4a7")]
TITLES=["退潮刻线","岸灯未点","过橹","回水","灯室初明","夜航"]
LEVELS=[377,365,348,327,308,292]


def col(hexval):
    return ImageColor.getrgb("#"+hexval)


def engrave(scene):
    sky,low,sun,ridge,sea,glint,ink,paper = map(col,PALETTES[scene])
    rng = random.Random(430 + scene)
    water_y = LEVELS[scene]
    image = Image.new("RGB",(W,H))
    d = ImageDraw.Draw(image)
    for y in range(H):
        u = min(y/345,1)
        d.line((0,y,W,y),fill=tuple(round(a*(1-u)+b*u) for a,b in zip(sky,low)))

    # The same horizon and fixed architecture are registered in every print.
    sx,sy = [(543,116),(555,145),(567,176),(579,207),(591,241),(641,98)][scene]
    radius = [59,57,55,55,43,26][scene]
    d.ellipse((sx-radius,sy-radius,sx+radius,sy+radius),fill=sun)
    for y in range(max(0,sy-radius),sy+radius,5):
        chord = math.sqrt(max(0,radius**2-(sy-y)**2))
        if chord > 3:
            start = int(sx+chord*.2)
            d.line((start,y,int(sx+chord),y),fill=tuple((a*4+b)//5 for a,b in zip(sun,low)))
    for cx,cy,scale in [(120+scene*6,94,.94),(405-scene*7,141,.58),(730-scene*3,97,.69)]:
        for j in range(15):
            x=cx+rng.randrange(-120,70)*scale
            y=cy+j*2
            length=rng.randrange(30,137)*scale*(1-abs(j-7)/18)
            d.line((x,y,x+length,y+1),fill=tuple((a+b*2)//3 for a,b in zip(sky,low)),width=1)
    # Headlands, isolated chimneys and an arched sea wall.
    hills=[(-10,267),(35,260),(78,262),(119,249),(149,251),(191,240),(231,248),
           (269,241),(300,247),(342,252),(380,247),(414,256),(455,253),(495,263),
           (536,260),(580,269),(628,257),(676,259),(709,250),(749,254),(795,243),(875,248)]
    d.polygon(hills+[(875,H),(-10,H)],fill=ridge)
    for x,y in [(22,245),(31,241),(45,250),(188,230),(210,239),(712,243),(749,235)]:
        d.rectangle((x,y,x+3,273),fill=ridge)
    d.rectangle((0,278,W,H),fill=sea)
    for j in range(620):
        x=rng.randrange(-45,W); y=rng.randrange(279,H)
        length=rng.randint(3,17)+int((y-278)/16)
        bright=glint if abs(x-sx)<(y-276)*.64+18 and rng.random()<.68 else ridge
        d.line((x,y,x+length,y+rng.choice([0,0,1])),fill=bright,width=1 if y<405 else 2)
    # Irregular wet ochre foreshore. With each tide this passes underwater.
    if water_y>299:
        edges=[(-5,water_y-8),(80,water_y-16),(159,water_y-7),(231,water_y-24),(319,water_y-22),
               (385,water_y-7),(453,water_y-2),(510,water_y+5),(482,water_y+11),
               (379,water_y+7),(282,water_y+12),(178,water_y+5),(85,water_y+14),(-5,water_y+15)]
        d.polygon(edges,fill=ridge)
        for j in range(110):
            x=rng.randrange(0,435); y=water_y+rng.randrange(-7,8)
            d.line((x,y,x+rng.randrange(3,18),y),fill=glint)
    # Wooden piles supporting an eastern landing, with printed cross-bracing.
    for x in (579,616,668,722,779,836):
        bottom=water_y+22+(x-579)//11
        d.polygon([(x,257),(x+8,257),(x+5,bottom),(x+1,bottom)],fill=ink)
        d.line((x+5,269,x+3,bottom-2),fill=ridge)
        if x<833:
            d.line((x+2,282,x+51,water_y+7),fill=ink,width=3)
            d.line((x+2,water_y+5,x+51,279),fill=ink,width=2)
    d.polygon([(567,259),(W,240),(W,258),(567,275)],fill=ink)
    d.line((569,261,W,242),fill=paper,width=2)
    for x in range(580,870,22):
        y=259-(x-568)*.065
        d.line((x,y,x,y-12),fill=ink,width=2)
    d.line((580,246,864,228), fill=ink,width=2)
    # Signal house with lit sash windows from print five onwards.
    d.polygon([(705,220),(777,214),(779,246),(705,250)],fill=ink)
    d.polygon([(694,219),(718,202),(761,199),(785,215)],fill=ink)
    d.line((699,218,776,213), fill=paper)
    for x in range(714,768,10):
        d.rectangle((x,223-(x-714)//17,x+5,231-(x-714)//17),fill=sun if scene>3 else ridge)
    d.line((781,235,781,169),fill=ink,width=2)
    d.polygon([(781,169),(805,173),(781,178)],fill=paper)
    # Fishing lugger passes across the fixed geometry.
    hx=[-41,64,215,370,505,606][scene]
    hy=water_y+37
    d.polygon([(hx-37,hy-4),(hx+43,hy-7),(hx+30,hy+4),(hx-17,hy+7)],fill=ink)
    d.line((hx-33,hy-3,hx+36,hy-6),fill=paper,width=2)
    d.line((hx+1,hy-6,hx-4,hy-85),fill=ink,width=3)
    d.polygon([(hx-8,hy-77),(hx-27,hy-19),(hx-5,hy-18)],fill=paper)
    d.polygon([(hx,hy-66),(hx+29,hy-21),(hx+3,hy-17)],fill=sun if scene<4 else ridge)
    d.line((hx-2,hy-82,hx+38,hy-7),fill=ink)
    # A foreground staff gives the changing water an absolute datum. Its
    # paint, worn edges and reflection are invented at drawing time.
    d.polygon([(125,173),(143,169),(150,water_y+50),(131,water_y+51)],fill=ink)
    d.polygon([(127,177),(136,174),(142,water_y+49),(134,water_y+50)],fill=paper)
    for k,y in enumerate(range(185,water_y+42,9)):
        x=128+round((y-179)*.032)
        length=9 if k%5==0 else (6 if k%2 else 4)
        d.line((x,y,x+length,y-1),fill=ink,width=2)
    d.line((115,178,145,169),fill=ink,width=3)
    for j in range(13):
        y=water_y+54+j*3
        x=137+int(5*math.sin(j*1.6))
        d.line((x-j//4,y,x+10-j//3,y),fill=ridge,width=2)
    # Birds, small but legible at projection size.
    for j in range(5):
        x=218+j*17+scene*22
        y=106+round(math.sin(j*1.3)*14)+scene*3
        d.line([(x-6,y-2),(x-2,y-1),(x,y+2),(x+3,y-2),(x+7,y-3)],fill=ink,width=1)
    array=np.asarray(image).astype(np.int16)
    grain=np.random.default_rng(1200+scene).normal(0,2.4,(H,W,1)).astype(np.int16)
    return Image.fromarray(np.uint8(np.clip(array+grain,0,255)))


def main():
    (ROOT/"assets").mkdir(parents=True,exist_ok=True)
    slides=[]
    for i,title in enumerate(TITLES):
        name=f"assets/tide-{i+1:02}.jpg"
        engrave(i).save(ROOT/name,quality=93,subsampling=0)
        slides.append({"title":title,"image":name,"hold_ms":[1600,1850,1650,1950,1800,2600][i],
                       "fade_ms":[1200,1400,1800,1600,2000,1650][i],
                       "curve":"linear" if i==2 else "smooth"})
    show={"version":1,"title":"潮尺  /  Soundings","opening_ms":900,
          "projectors":{"A":{"advance_ms":1150,"capacity":80},"B":{"advance_ms":1350,"capacity":80}},
          "slides":slides}
    (ROOT/"show.json").write_text(json.dumps(show,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
