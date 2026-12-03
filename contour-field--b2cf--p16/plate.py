"""Build the comparison plate from previously exported PNGs and CSV rows."""
import csv
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageOps

out=Path('demo')
paper='#f2efe6'
ink='#182d31'
grey='#4c6363'
teal='#15645c'
rust='#a94e31'
plate=Image.new('RGB',(1152,816),paper)
d=ImageDraw.Draw(plate)


def text(x,y,s,size,color=ink):
    d.text((x,y),s,font=ImageFont.load_default(size=size),fill=color)


def line(x,y,X,Y,color=ink,width=1):
    d.line((x,y,X,Y),fill=color,width=width)


def face(path,box,bg=paper,fg=ink,outlined=False):
    mask=Image.open(path).convert('L')
    tile=ImageOps.colorize(mask,bg,fg).resize((box[2],box[3]),Image.Resampling.NEAREST)
    plate.paste(tile,box[:2])
    if outlined:
        d.rectangle((box[0],box[1],box[0]+box[2]-1,box[1]+box[3]-1),outline=grey)


rows={int(r['texture_size']):r for r in csv.DictReader(open('evidence/parameter-sweep.csv')) if r['half_range']=='6'}
text(37,22,'FORM STUDIES  /  DISTANCE TEXTURES',16,teal)
text(37,48,'Keel',62)
text(244,69,'Single-channel casting proof',26)
line(38,128,1113,128)
face(out/'reference-144.png',(38,153,343,343),bg='#e2e0d5',fg=ink)
text(38,506,'Vector reference',25)
text(38,544,'144 px  /  8 x 8 coverage',17,grey)
text(414,152,'Texture resolution',27)
text(414,194,'Same outline and viewport, sampled at four densities.',18,grey)
for i,n in enumerate((12,24,48,96)):
    x=414+i*175
    face(out/f'from-{n}.png',(x,236,150,150),bg='#e2e0d5',fg=ink)
    text(x,399,f'{n} x {n}',25)
    text(x,437,'Hole centre',15,grey)
    opened=rows[n]['pinhole_center_open']=='True'
    text(x,459,'Open' if opened else 'Filled',20,teal if opened else rust)
    text(x,505,'Tip retreat',15,grey)
    text(x,527,f"{float(rows[n]['tip_retreat_world']):.2f} units",19)
line(38,584,1113,584)
face(out/'field-48.png',(38,613,158,158),bg='#071d22',fg='#f8f6e9')
text(217,612,'Encoded field',24)
text(217,656,'48 x 48 texels',17,grey)
text(217,685,'Light values lie inside.',17,grey)
text(217,715,'Half-range: 6 units.',17,grey)
line(491,612,491,770,'#b6b9ab')
text(522,612,'Absolute coverage error',24)
text(522,654,'Average over the 144 x 144 display',16,grey)
for i,n in enumerate((12,24,48,96)):
    y=686+22*i
    value=float(rows[n]['coverage_mean_abs'])
    text(522,y-3,str(n)+' px',14)
    line(592,y+8,592+int(335*value/.045),y+8,teal,5)
    text(947,y-3,f'{value:.2%}',15)
line(38,792,1113,792)
plate.save(out/'proof-plate.png')
