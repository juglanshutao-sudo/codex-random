"""Compose an A4 press proof from the 3600-pixel Breakwater original."""
import argparse
import json
import os
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from cut import PROFILES, RENDERER


def make_proof(master):
    if master.size != (3600,4500) or master.mode != 'RGB':
        raise ValueError('print the 3600 × 4500 RGB master first')
    if any(abs(d-300) > .1 for d in master.info.get('dpi',(0,0))):
        raise ValueError('input must carry a 300 ppi print resolution')
    recipe = json.loads(master.info.get('Recipe','{}'))
    if not isinstance(recipe,dict) or recipe.get('renderer_version') != RENDERER or recipe.get('profile') not in PROFILES:
        raise ValueError('expected a version 3 Breakwater print with a known profile')
    page = Image.new('RGB',(2480,3508),'#f5f1e7')
    draw = ImageDraw.Draw(page)
    ink,accent='#203c3c','#956043'
    def label(x,y,words,size,fill=ink):
        draw.text((x,y),words,font=ImageFont.load_default(size=size),fill=fill)
    label(156,118,'FACET SUNDRY     /     PRINT WORKSHOP',34,accent)
    label(151,193,'Breakwater',166)
    label(158,411,'Actual-size detail',60)
    label(158,501,'300 pixels per inch    /    Print on A4 at 100%',35)
    # Never resample the detail. One input pixel occupies one 300-ppi proof pixel.
    box = (1150,670,3318,2110)
    page.paste(master.crop(box),(156,605))
    draw.line((156,2110,2324,2110),fill=ink,width=4)
    reduced = master.resize((680,850),Image.Resampling.LANCZOS)
    page.paste(reduced,(156,2184))
    label(945,2190,'Crown section',63)
    label(947,2290,
          f"{recipe['profile'].upper()}     /     BEVEL {recipe['bevel']:g}     /     LIGHT {recipe['light']:g}°",
          32,accent)
    origin_x,origin_y=950,2690
    width,height=1060,450
    points=[(round(origin_x+u*width),round(origin_y-v*height))
            for u,v in PROFILES[recipe['profile']]]
    draw.polygon([*points,(points[-1][0]+180,points[-1][1]),
                  (points[-1][0]+180,origin_y+35),(origin_x,origin_y+35)],
                 fill='#b8ccc0')
    draw.line([*points,(points[-1][0]+180,points[-1][1])],fill=ink,width=9)
    label(948,2756,'Edge',34)
    label(2050,2756,'Table',34)
    label(948,2901,'Edition     '+recipe['palette'].upper(),42)
    label(948,2976,'Artist proof     /     v'+recipe['renderer_version'],34)
    draw.line((156,3125,2324,3125),fill=ink,width=3)
    label(156,3180,'50 mm',44)
    start=161
    for i in range(11):
        x=start+round(300*5*i/25.4)
        draw.line((x,3310,x,3260 if i%2==0 else 3282),fill=ink,width=4)
    draw.line((start,3310,start+round(300*50/25.4),3310),fill=ink,width=4)
    label(947,3195,'Measure the bar to check printer scaling.',37)
    return page


def cli():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('master',type=Path)
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    try:
        if args.output.suffix.lower() != '.pdf':
            raise ValueError('output needs a .pdf extension')
        with Image.open(args.master) as master:
            page=make_proof(master)
        with tempfile.NamedTemporaryFile(dir=args.output.parent,delete=False) as stream:
            temp=Path(stream.name)
        try:
            page.save(temp,'PDF',dpi=(300,300),quality=95,subsampling=0,
                      title='Breakwater | A4 actual-size proof',author='Facet Sundry',
                      creationDate=None,modDate=None)
            os.replace(temp,args.output)
        finally:
            temp.unlink(missing_ok=True)
    except (OSError,ValueError,KeyError,TypeError) as e:
        parser.exit(2,f'proof: {e}\n')


if __name__=='__main__':
    cli()
