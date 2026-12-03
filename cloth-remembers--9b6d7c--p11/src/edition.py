"""Build the press kit and original digital edition from the editable score."""
import argparse
import csv
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

from geometry import load
from light import heightfield, paper_surface, render
from plates import make_pdf, svg_source


def font(size,serif=False,cjk=False):
    for name in ([f'Noto{"Serif" if serif else "Sans"}CJK-Regular.ttc'] if cjk else []) + (
            ['DejaVuSerif.ttf'] if serif else ['DejaVuSans.ttf']):
        try:
            # Pillow resolves fontconfig paths on Linux via FreeType search.
            return ImageFont.truetype(name,size,index=2 if cjk and 'CJK' in name else 0)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


def gallery(works,where):
    canvas = Image.new('RGB',(1830,884),'#343c32')
    d = ImageDraw.Draw(canvas)
    d.text((57,39),'桌布上的空位',font=font(66,serif=True,cjk=True),fill='#f5efde')
    d.text((61,143),'THE CLOTH REMEMBERS',font=font(21),fill='#d7d6c2')
    d.text((1758,148),'无墨纸上三联   /   数字侧光印样',font=font(21,cjk=True),fill='#d7d6c2',anchor='ra')
    d.line((60,201,1770,201),fill='#93977d',width=1)
    records=[('三只碗','碗收走，三道底足还在。'),
             ('椅子挪开以后','桌布被椅背轻轻扯了一下。'),
             ('手掌停在这里','手掌经过的地方先静下来。')]
    for i,((item,_,_,_), (title,line)) in enumerate(zip(works,records)):
        x=60+i*581
        y=254
        im=Image.open(where/'art'/f'{item["id"]}-proof.jpg')
        im.thumbnail((548,420),Image.Resampling.LANCZOS)
        shadow=Image.new('RGBA',(im.width+34,im.height+34))
        ImageDraw.Draw(shadow).rectangle((10,11,im.width+9,im.height+10),fill=(6,11,5,150))
        canvas.paste(shadow.filter(ImageFilter.GaussianBlur(7)),(x-8,y-4),shadow.filter(ImageFilter.GaussianBlur(7)))
        canvas.paste(im,(x,y))
        bottom=y+im.height
        d.text((x,bottom+29),f'0{i+1}',font=font(19),fill='#c0c5a9')
        d.text((x+48,bottom+16),title,font=font(31,serif=True,cjk=True),fill='#f3ecd9')
        d.text((x+49,bottom+75),line,font=font(19,cjk=True),fill='#cdd2b9')
    canvas.save(where/'art'/'triptych.jpg',quality=94,optimize=True)


def light_sheet(paths,name):
    w,h=570,460
    sheet=Image.new('RGB',(2*w,2*h),'#3c453a')
    draw=ImageDraw.Draw(sheet)
    for i,(direction,path) in enumerate(paths):
        x,y=w*(i%2),h*(i//2)
        im=Image.open(path)
        im.thumbnail((w-28,h-64),Image.Resampling.LANCZOS)
        sheet.paste(im,(x+(w-im.width)//2,y+15))
        draw.text((x+27,y+h-39),'Light from '+direction,font=font(19),fill='#f2ead6')
    sheet.save(name,quality=93,optimize=True)


def build(source,size,paper,out):
    works,gap=load(source,size,paper)
    for name in ['art','plates','evidence','light','vectors']:
        (out/name).mkdir(parents=True,exist_ok=True)
    with (out/'evidence'/'geometry.csv').open('w') as f:
        writer=csv.writer(f)
        writer.writerow(['piece','stroke_count','min_strip_mm','allowance_per_side_mm','min_web_mm','closest_a','closest_b'])
        for item,strokes,clearance,pair in works:
            writer.writerow([item['id'],len(strokes),min(s.width for s in strokes),round(gap,4),round(clearance,4),*pair])
            idx=item['id']
            make_pdf(out/'plates'/f'{idx}-pair.pdf',item,strokes,size,paper,gap)
            svg_source(out/'vectors'/f'{idx}.svg',item,strokes,size)
            if idx=='04':
                continue
            for ppm,directions in [(12,['proof']),(6,['west','east','north','south'])]:
                z=heightfield(strokes,size,ppm)
                grain=paper_surface(z.shape,int(idx))
                paths=[]
                for direction in directions:
                    folder='art' if direction=='proof' else 'light'
                    dest=out/folder/f'{idx}-{direction}.jpg'
                    render(z,grain,ppm,direction).save(dest,quality=94,optimize=True,
                                                        subsampling=0,dpi=(ppm*25.4,ppm*25.4))
                    paths.append((direction,dest))
                if ppm==6:
                    light_sheet(paths,out/'light'/f'{idx}-four.jpg')
    gallery(works[:3],out)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--source',type=Path,default=Path('input/nights.json'))
    cli.add_argument('--paper',type=float,default=.20,help='paper thickness in mm')
    cli.add_argument('--size',type=float,nargs=2,default=[168,128],metavar=('W_MM','H_MM'))
    cli.add_argument('--out',type=Path,default=Path('.'))
    args=cli.parse_args()
    try:
        build(args.source,args.size,args.paper,args.out)
    except ValueError as exc:
        cli.error(str(exc))
