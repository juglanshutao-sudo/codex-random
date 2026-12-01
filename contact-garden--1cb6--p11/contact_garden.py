#!/usr/bin/env python3
"""Contact Garden • reproducible digital contact prints."""
import argparse
import hashlib
from html import escape
import json
import math
from pathlib import Path
import shutil
import subprocess
import tempfile

from growth import FAMILIES, coord, grow, stream

PAPERS={"folio": (600,800), "square": (680,680), "wide": (850,620)}
INK="#1c3541"
STOCK="#eae6d7"
MONO="DejaVu Sans Mono,monospace"
SERIF="Liberation Serif,serif"


def mix(a,b,t):
    return "#"+"".join(f"{round(a[i]+(b[i]-a[i])*t):02x}" for i in range(3))


def svg_text(x,y,size,value,*,face=MONO,attrs="",color=INK):
    return f'<text x="{x}" y="{y}" fill="{color}" font-family="{face}" font-size="{size}" {attrs}>{escape(value)}</text>'


def deckle(x,y,w,h,r):
    pts=[]
    for start,dx,dy,n in [((x,y),w,0,88),((x+w,y),0,h,98),((x+w,y+h),-w,0,88),((x,y+h),0,-h,98)]:
        for i in range(n):
            z=r.uniform(-1.25,1.25)
            pts.append((start[0]+dx*i/n+(z if dy else 0),start[1]+dy*i/n+(z if dx else 0)))
    return "M"+" L".join(map(coord,pts))+" Z"


def grain_pattern(r):
    dots=[]
    for i in range(145):
        tone="#fff8dd" if i%3 else "#082f59"
        dots.append(f'<circle cx="{r.random()*137:.2f}" cy="{r.random()*127:.2f}" r="{r.uniform(.23,.85):.2f}" fill="{tone}" opacity="{r.uniform(.15,.56):.2f}"/>')
    for i in range(18):
        x,y=r.random()*137,r.random()*127
        dots.append(f'<path d="M{x:.1f},{y:.1f}q2,-.8 4.4,.1" fill="none" stroke="#ebeada" stroke-width=".55" opacity=".2"/>')
    return "".join(dots)


def bristle_edge(x,y,w,h,r,prefix):
    # Escaped fibers along the two ends of the coating brush.
    strokes=[]
    for i in range(100):
        start=x+r.uniform(1,w-1)
        top=i%2==0
        edge=y if top else y+h
        length=r.uniform(1.2,6.4)*(-1 if top else 1)
        strokes.append(f'<path d="M{start:.2f},{edge:.2f}l{r.uniform(-.35,.35):.2f},{length:.2f}" stroke-width="{r.uniform(.44,1.6):.2f}"/>')
    return f'<g stroke="url(#{prefix}bath)" opacity=".39">{"".join(strokes)}</g>'


def plate(seed,index,family,exposure,paper,grain,pressure):
    w,h=PAPERS[paper]
    x,y=24,24
    fw,fh=w-48,h-136
    prefix=f"p{index}-"
    plant=grow(seed,index,family)
    x0,y0,x1,y1=plant.bounds()
    inner_w,inner_h=fw-62,fh-87
    scale=min(inner_w/(x1-x0),inner_h/(y1-y0))
    ox=x+(fw-(x1-x0)*scale)*.5-x0*scale
    oy=y+44+(inner_h-(y1-y0)*scale)*.5-y0*scale
    transform=f"translate({ox:.4f} {oy:.4f}) scale({scale:.6f})"
    contour=hashlib.sha256("\n".join(m.d for m in plant.marks).encode()).hexdigest()
    title,cn,caption=FAMILIES[family]
    code=hashlib.sha256(seed.encode()).hexdigest()[:6].upper()
    meta=dict(edition="Contact Garden 1",seed=seed,plate=index,family=family,title=title,
              exposure=exposure,paper=paper,grain=grain,pressure=pressure,contour_sha256=contour,
              marks=len(plant.marks),size=[w,h],caption=caption)
    r=stream("paper",seed,index)
    edge=deckle(x,y,fw,fh,r)
    top=mix((49,111,142),(9,47,81),exposure)
    middle=mix((61,128,155),(12,61,109),exposure)
    base=mix((40,104,141),(9,36,80),exposure)
    pale=mix((239,238,213),(211,228,220),exposure)
    strata=[[],[],[]]
    for ordinal,m in enumerate(plant.marks):
        alpha=max(.1,min(.95,m.opacity*(1.12-.26*exposure)))
        if m.width:
            style=f'fill="none" stroke="currentColor" stroke-width="{m.width}" stroke-linecap="round"'
        else:
            style='fill="currentColor"'
        # Opaque axes sit closest; thin tissue and inflated seed cases lift further.
        level=0 if m.role=="stem" else (2 if m.role=="vessel" or (m.role=="blade" and ordinal%4==0) else 1)
        strata[level].append(f'<path class="{m.role}" d="{m.d}" {style} opacity="{alpha:.3f}"/>')
    grad=f'<linearGradient id="{prefix}bath" x1="0" y1="0" x2=".68" y2="1"><stop stop-color="{top}"/><stop offset=".53" stop-color="{middle}"/><stop offset="1" stop-color="{base}"/></linearGradient>'
    filters=[]
    for k in range(1,3):
        radius=(.55+k*.9)*(1-pressure)
        filters.append(f'<filter id="{prefix}lift{k}" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="{radius:.3f}"/></filter>')
    organs="".join(f'<g id="{prefix}stratum{i}">{"".join(paths)}</g>' for i,paths in enumerate(strata))
    defs=(f'<defs>{grad}<radialGradient id="{prefix}pool" cx=".27" cy=".28" r=".81"><stop stop-color="#84bdc1" stop-opacity=".23"/><stop offset=".55" stop-color="#77a4ad" stop-opacity="0"/><stop offset="1" stop-color="#091e50" stop-opacity=".20"/></radialGradient>'
          f'<pattern id="{prefix}fiber" patternUnits="userSpaceOnUse" width="137" height="127">{grain_pattern(r)}</pattern>'
          f'<path id="{prefix}coat" d="{edge}"/><g id="{prefix}growth">{organs}</g>{"".join(filters)}</defs>')
    def use(name,attrs):
        return f'<use href="#{prefix}{name}" xlink:href="#{prefix}{name}" {attrs}/>'
    paper_layer=(f'<g id="{prefix}paper"><rect width="{w}" height="{h}" fill="{STOCK}"/>'
                 +use("coat",f'fill="url(#{prefix}bath)"')+use("coat",f'fill="url(#{prefix}pool)"')
                 +bristle_edge(x,y,fw,fh,r,prefix)+'</g>')
    impressions=[]
    for k in range(3):
        lift=(1-pressure)*k
        dist=.5+lift*4
        halo=f'filter="url(#{prefix}lift{k})"' if k and pressure<1 else ""
        impressions.append(use(f"stratum{k}",f'transform="translate({dist:.3f} {dist*.58:.3f})" color="#a0c4c4" opacity="{.12+lift*.21:.3f}" {halo}'))
    for k in range(3):
        # Lifted organs register a weaker direct imprint; the cast spreads underneath.
        impressions.append(use(f"stratum{k}",f'color="{pale}" opacity="{1-(1-pressure)*k*.115:.4f}"'))
    form_layer=f'<g id="{prefix}impression" transform="{transform}">{"".join(impressions)}</g>'
    surface=f'<g id="{prefix}surface" opacity="{grain}">'+use("coat",f'fill="url(#{prefix}fiber)"')+'</g>'
    labels=svg_text(40,49,9.5,"C / G     •     LITTORAL STUDIES",color="#c3d9d8",attrs='letter-spacing="1.3"')
    labels+=svg_text(w-40,49,9.5,f"FIELD   {index:02}",color="#c3d9d8",attrs='letter-spacing="1.3" text-anchor="end"')
    labels+=svg_text(28,h-81,9.5,"CONTACT GARDEN     /     SPECIMEN ALBUM",attrs='letter-spacing="1.4"')
    labels+=svg_text(27,h-42,38,title,face=SERIF,attrs='font-style="italic"')
    labels+=svg_text(w-26,h-59,11,f"{code}  /  {index:03}",attrs='text-anchor="end"')
    labels+=svg_text(w-26,h-42,9.7,f"E {exposure:.2f}    P {pressure:.2f}",attrs='text-anchor="end"')
    labels+=f'<path d="M27 {h-27}H{w-26}" stroke="{INK}" stroke-width=".7"/>'
    content=(f'<title>{escape(title)} • plate {index}</title><desc>{escape(caption)} Digital cyanotype of a fictional plant.</desc>'
             f'<metadata>{escape(json.dumps(meta,ensure_ascii=False,sort_keys=True))}</metadata>'
             f'{defs}{paper_layer}{form_layer}{surface}<g id="{prefix}letterpress">{labels}</g>')
    return meta,content


def bounded_float(value):
    try:
        n=float(value)
    except ValueError:
        raise argparse.ArgumentTypeError("expected a number from 0 to 1")
    if not 0<=n<=1:
        raise argparse.ArgumentTypeError("expected 0 to 1")
    return n


def bounded_int(value):
    n=int(value)
    if not 1<=n<=24:
        raise argparse.ArgumentTypeError("expected 1 to 24")
    return n


def xml_doc(w,h,body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
            f'viewBox="0 0 {w} {h}" width="{w}" height="{h}">\n{body}\n</svg>\n')


def run(args):
    dest=args.out
    if dest.exists():
        raise ValueError(f"output already exists: {dest}. Choose a new directory.")
    if args.png and not shutil.which("inkscape"):
        raise ValueError("--png requires the Inkscape executable on PATH")
    if not args.seed or not args.seed.isprintable():
        raise ValueError("seed must be nonempty printable text")
    dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as work:
        temp=Path(work)/"edition"
        temp.mkdir()
        w,h=PAPERS[args.paper]
        cols=min(3,args.count)
        rows=math.ceil(args.count/cols)
        gap=20
        sw=cols*(w+gap)+gap
        sh=rows*(h+gap)+gap
        sheet=[f'<title>Contact Garden • contact sheet</title><rect width="{sw}" height="{sh}" fill="#233e46"/>']
        metadata=[]
        for i in range(1,args.count+1):
            family=list(FAMILIES)[(i-1)%3] if args.family=="mixed" else args.family
            m,body=plate(args.seed,i,family,args.exposure,args.paper,args.grain,args.pressure)
            fn=f"{i:02}-{family}.svg"
            (temp/fn).write_text(xml_doc(w,h,body),encoding="utf-8")
            metadata.append(dict(file=fn,**m))
            col,row=(i-1)%cols,(i-1)//cols
            sheet.append(f'<svg x="{gap+col*(w+gap)}" y="{gap+row*(h+gap)}" width="{w}" height="{h}" viewBox="0 0 {w} {h}">{body}</svg>')
        (temp/"contact-sheet.svg").write_text(xml_doc(sw,sh,"\n".join(sheet)),encoding="utf-8")
        (temp/"edition.json").write_text(json.dumps(metadata,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
        if args.png:
            for svg in sorted(temp.glob("*.svg")):
                width=1080 if svg.stem=="contact-sheet" else 720
                result=subprocess.run(["inkscape",str(svg),"-w",str(width),"-o",str(svg.with_suffix(".png"))],
                                      capture_output=True,text=True)
                if result.returncode:
                    raise ValueError("PNG renderer failed: "+result.stderr.strip())
        temp.rename(dest)
    print(f"{args.count} plates • {dest}/contact-sheet.svg")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed",default="ebb-tide",help="edition seed, any printable text")
    parser.add_argument("--count",type=bounded_int,default=3,help="1 to 24")
    parser.add_argument("--family",choices=["mixed",*FAMILIES],default="mixed")
    parser.add_argument("--exposure",type=bounded_float,default=.70,help="0 to 1")
    parser.add_argument("--pressure",type=bounded_float,default=.66,help="contact pressure, 0 for lifted tissue, 1 for flat")
    parser.add_argument("--grain",type=bounded_float,default=.75,help="surface texture strength, 0 to 1")
    parser.add_argument("--paper",choices=PAPERS,default="folio")
    parser.add_argument("--png",action="store_true",help="also render PNG proofs using Inkscape")
    parser.add_argument("--out",required=True,type=Path,help="new edition directory")
    args=parser.parse_args()
    try:
        run(args)
    except (ValueError,OSError) as exc:
        parser.exit(2,f"Contact Garden: {exc}\n")


if __name__=="__main__":
    main()
