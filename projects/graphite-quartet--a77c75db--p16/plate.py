"""Print-sized vector action plate. Each trace comes from the sounding knots."""
from html import escape

import numpy as np
from scipy.interpolate import PchipInterpolator

from graphite import PENCILS

INK = ["#145854", "#a54529", "#645383", "#685323"]
PAPER = "#f7f2e6"
TYPE = "#202d2d"
QUIET = "#52605a"


def make_plate(work, groups, destination):
    final_y = 220 + 235 * len(work["chapters"])
    xml = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1100 {final_y}" role="img" aria-labelledby="title desc">',
           '<title id="title">Graphite Quartet / movement score</title>',
           '<desc id="desc">Spatial traces and elapsed time for the four movements. Broken lines indicate silent travel. Height shows pressure.</desc>',
           f'<rect width="1100" height="{final_y}" fill="{PAPER}"/>']
    def label(x,y,content,size=14,color=TYPE,bold=False,serif=False):
        font = "Georgia,serif" if serif else "DejaVu Sans,sans-serif"
        xml.append(f'<text x="{x}" y="{y}" fill="{color}" font-family="{font}" font-size="{size}" font-weight="{700 if bold else 400}">{escape(str(content))}</text>')
    def line(x1,y1,x2,y2,color,width=1,dash=None):
        style = f' stroke-dasharray="{dash}"' if dash else ""
        xml.append(f'<path d="M{x1:.2f} {y1:.2f} L{x2:.2f} {y2:.2f}" fill="none" stroke="{color}" stroke-width="{width}"{style}/>')
    def dot(x,y,r,color):
        xml.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r}" fill="{color}"/>')
    label(42,46,"STUDY FOR FOUR PENCILS     /     ACTION SCORE",14,QUIET,True)
    label(40,102,"Fold a Blank Sheet",54,TYPE,False,True)
    label(44,135,"Dot marks contact. Broken lines join silent lifts. Ribbon height follows pressure.",17)
    line(42,159,1058,159,TYPE,1.8)
    label(48,185,"PAGE TRACE   /   MM",12,QUIET,True)
    label(400,185,"CONTACT BY PLAYER   /   SECONDS FROM MOVEMENT START",12,QUIET,True)
    for idx,ch in enumerate(work["chapters"]):
        top = 205 + idx * 235
        label(45,top+15,ch["id"] + "   " + ch["english"],26,TYPE,False,True)
        X,Y = 48,top+38
        w,h = 265,150
        line(X,Y+h,X+w,Y+h,"#bebcaf")
        line(X,Y,X,Y+h,"#bebcaf")
        for mm in (20,40,60,80):
            xx = X + mm * 2.90
            line(xx,Y,xx,Y+h,"#dcd9cc",.6)
            label(xx-6,Y+h+15,mm,10,QUIET)
        for mm in (20,40,60):
            yy = Y+(mm-10)*2.55
            line(X,yy,X+w,yy,"#dcd9cc",.6)
            label(X-17,yy+3,mm,9,QUIET)
        events = sorted(groups[ch["id"]],key=lambda e:e["start"])
        last = {}
        for event in events:
            voice = event["voice"]
            k = event["knots"]
            coords = PchipInterpolator(k[:,0],k[:,1:3],axis=0)(np.linspace(0,1,56))
            xy = [(X + x*2.90,Y+(y-10)*2.55) for x,y in coords]
            if voice in last:
                line(*last[voice],*xy[0],INK[voice],.65,"2.2 3.5")
            pts = " ".join(f"{x:.2f},{y:.2f}" for x,y in xy)
            xml.append(f'<polyline points="{pts}" fill="none" stroke="{INK[voice]}" stroke-width="1.6" stroke-linecap="round"/>')
            dot(*xy[0],2.0,INK[voice])
            last[voice] = xy[-1]
        gx,gw = 409,638
        unit = gw / ch["seconds"]
        for tick in range(0,int(ch["seconds"])+1,2):
            xx = gx + tick*unit
            line(xx,Y,xx,Y+146,"#d6d3c8",.8)
            label(xx-3,Y+165,tick,10,QUIET)
        for voice,pen in enumerate(PENCILS):
            y = Y+24+37*voice
            label(365,y+3,pen.name,15,INK[voice],True)
            line(gx,y,gx+gw,y,"#c7c7bb",.8)
        for event in events:
            voice = event["voice"]
            y = Y+24+37*voice
            k = event["knots"]
            t = np.linspace(0,1,30)
            p = PchipInterpolator(k[:,0],k[:,3])(t)
            xx = gx + (event["start"] + t*event["dur"])*unit
            outline = [(xx[0],y)] + list(zip(xx,y-19*p)) + [(xx[-1],y)]
            pts = " ".join(f"{x:.2f},{yy:.2f}" for x,yy in outline)
            xml.append(f'<polygon points="{pts}" fill="{INK[voice]}"/>')
            dot(xx[0],y,1.8,INK[voice])
        line(42,top+217,1058,top+217,"#92958b",.8)
    destination.write_text("\n".join(xml+["</svg>"]) + "\n")
