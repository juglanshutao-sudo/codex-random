"""Build an annotated, reproducible reading print of the two exposed plates."""
import argparse
import csv
from datetime import date,timedelta
import json
from pathlib import Path

import numpy as np
from PIL import Image,ImageDraw,ImageFont
import emulsion as e

ROOT = Path(__file__).resolve().parent
PLATES = [ROOT/'plates/01-dry-dock',ROOT/'plates/02-midnight']
COLORS = ['#ffc77a','#9ce6ec','#ffaeac']


def recipe(path):
    return json.loads((path/'recipe.json').read_text())


def bearing(angle):
    compass = ['N','NNE','NE','ENE','E','ESE','SE','SSE','S','SSW','SW','WSW','W','WNW','NW','NNW']
    return f'{angle%360:.0f}° {compass[round(angle/22.5)%16]}'


def markers(r):
    first = date.fromisoformat(r['start'])
    w,h = r['width'], round(.64*r['width'])
    mask = e.landscape(w,h,r['top'],r['scene'])
    times = np.arange(1440,dtype=float)
    selected = []
    for portion,x_target in zip(np.array_split(np.arange(r['days']),3), [.30,.50,.71]):
        # For each third of the season look near its midpoint for an actual
        # clear patch at the requested horizontal part of the print.
        options = []
        for index in portion:
            day = first+timedelta(days=int(index))
            az,alt = e.sun(day,times,r['lat'],r['lon'])
            x,y,inside = e.project(az,alt,r['facing'],r['fov'],w,h,r['top'])
            weather = e.transmission(day,r['seed'],times,r['weather'])
            ix,iy = np.rint(np.clip(x,0,w-1)).astype(int),np.rint(np.clip(y,0,h-1)).astype(int)
            eligible = inside & (alt>0) & ~mask[iy,ix] & (weather>.2)
            if not np.any(eligible):
                continue
            score = abs(x/(w-1)-x_target) + .08*abs(index-np.median(portion))/len(portion)
            score[~eligible] = np.inf
            t = int(np.argmin(score))
            options.append((score[t],dict(date=day.isoformat(),mean_solar_min=t,
                                          pixel_x=float(x[t]),pixel_y=float(y[t]),
                                          transmission=float(weather[t]))))
        if options:
            selected.append(min(options,key=lambda entry:entry[0])[1])
    return selected


def make(dest):
    dest.mkdir(parents=True,exist_ok=True)
    paper,ink,muted = '#f4f0e7','#182f33','#4c6263'
    canvas = Image.new('RGB',(1100,1132),paper)
    draw = ImageDraw.Draw(canvas)
    def label(x,y,s,size,fill=ink,anchor='la'):
        draw.text((x,y),s,fill=fill,font=ImageFont.load_default(size=size),anchor=anchor)
    label(40,28,'A season on paper',46)
    label(42,90,'Solar Emulsion   /   Two simulated solargraphs and six timed sightings',21,muted)
    records=[]
    for i,(path,title) in enumerate(zip(PLATES,['Dry dock','Midnight ridge'])):
        r=recipe(path)
        pts=markers(r)
        y0=169+i*488
        x0=40
        w,h=660,422
        with Image.open(path/'positive.png') as im:
            ow,oh=im.size
            canvas.paste(im.resize((w,h),Image.Resampling.LANCZOS),(x0,y0))
        for x,heading,anchor in [(x0,r['facing']-r['fov']/2,'ls'),(x0+w/2,r['facing'],'ms'),(x0+w,r['facing']+r['fov']/2,'rs')]:
            label(x,y0-9,bearing(heading),16,muted,anchor)
        label(729,y0-1,title,36)
        label(730,y0+52,f"{r['lat']:+.2f}° lat   {r['lon']:+.2f}° lon",20)
        label(730,y0+81,f"{r['days']} days   /   Facing {bearing(r['facing'])}",17)
        first=date.fromisoformat(r['start'])
        last=first+timedelta(days=r['days']-1)
        label(730,y0+111,f"{first.isoformat()}   to   {last.isoformat()}",17)
        for k,p in enumerate(pts):
            cx=x0+round((w-1)*p['pixel_x']/(ow-1))
            cy=y0+round((h-1)*p['pixel_y']/(oh-1))
            draw.ellipse((cx-6,cy-6,cx+6,cy+6),outline=COLORS[k],width=2)
            label(cx+9,cy-20,chr(65+k),17,COLORS[k])
            y=y0+162+k*32
            draw.ellipse((731,y+2,744,y+15),fill=COLORS[k],outline=ink)
            t=p['mean_solar_min']
            label(755,y-2,f"{chr(65+k)}   {p['date']}   {t//60:02d}:{t%60:02d}",18)
            records.append(dict(plate=path.name,id=chr(65+k),**p))
        with Image.open(path/'negative.png') as neg:
            canvas.paste(neg.resize((160,102),Image.Resampling.LANCZOS),(731,y0+308))
        label(904,y0+344,'Negative scan',17,muted)
        if i == 0:
            draw.line((40,y0+444,1060,y0+444),fill='#a7b4b1')
    label(40,1094,'A-C mark visible solar centres in local mean solar time. Bearings increase clockwise from true north.',18,muted)
    canvas.save(dest/'reading-print.jpg',quality=93,subsampling=0)
    with (dest/'sightings.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=records[0].keys())
        writer.writeheader()
        writer.writerows(records)


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path,default=ROOT/'evidence/v3')
    make(p.parse_args().output)
