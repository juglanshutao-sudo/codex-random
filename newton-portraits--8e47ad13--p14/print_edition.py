"""Draw the three exposures and turn them into a numbered print and reading room."""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageColor, ImageDraw, ImageFont

from field import Edition, counts, field, samples

HERE = Path(__file__).resolve().parent
PAPER = "#f4efe3"
INK = "#223733"
MUTED = "#495e55"
RULE = "#a3ada0"
TITLES = ["Departure", "Crossing", "Return"]
ROMAN = ["I", "II", "III"]
TIMES = [0, .5, 1]


def rgb(hex_code):
    return np.array(ImageColor.getrgb(hex_code))


def tint(base, travel):
    # Signed angular travel mixes the same ink toward charcoal or paper.
    v = np.tanh(travel / 3.1)[..., None]
    return base + np.maximum(v, 0)*.62*(rgb(PAPER)-base) + np.maximum(-v, 0)*.64*(rgb(INK)-base)


def portrait(ed, t, size):
    grid = samples(size, ed.half_window)
    roots = ed.at(t)
    # Strips bound temporary memory independently of the output area.
    rows, turn_rows = [], []
    for stripe in np.array_split(grid, max(1, (size+31)//32)):
        ids, _, turns = field(stripe, roots, ed.steps, ed.tolerance)
        rows.append(ids)
        turn_rows.append(turns)
    ids, turns = np.vstack(rows), np.vstack(turn_rows)
    bases = np.array([rgb(x) for x in ed.inks])[ids]
    colors = tint(bases, turns)
    colors[ids < 0] = rgb(INK)
    img = Image.fromarray(np.rint(colors).astype("uint8"))
    return img, Image.fromarray((ids < 0).astype("uint8")*255).convert("1"), counts(ids, turns)


def font(size, face="sans"):
    # Standard DejaVu names resolve through Pillow's system font search.
    names = {"sans":"DejaVuSans.ttf", "serif":"DejaVuSerif.ttf",
             "italic":"DejaVuSerifCondensed-Italic.ttf", "mono":"DejaVuSansMono.ttf"}
    return ImageFont.truetype(names[face], size)


def letterspace(draw, xy, string, size=14, spacing=2):
    x,y = xy
    f = font(size, "mono")
    for char in string:
        draw.text((x,y), char, font=f, fill=MUTED)
        x += f.getlength(char) + spacing


def poster(ed, imgs, records):
    w, h = 1584, 1020
    sheet = Image.new("RGB", (w,h), PAPER)
    d = ImageDraw.Draw(sheet)
    margin, pw, gap = 57, 478, 18
    letterspace(d,(margin,31),"NEWTON PORTRAITS",16,3)
    d.text((w-margin,31),"EDITION 01   /   THREE EXPOSURES",font=font(15,"mono"),fill=MUTED,anchor="ra")
    d.line((margin,69,w-margin,69), fill=INK,width=2)
    d.text((margin-3,85),"The Root Exchange", font=font(70,"serif"),fill=INK)
    d.text((w-margin,112),"Two roots trade places.",font=font(24,"italic"),fill=INK,anchor="ra")
    d.text((w-margin,147),"A third holds still.",font=font(24,"italic"),fill=INK,anchor="ra")
    size_label = imgs[0].width
    for i,(img,meta) in enumerate(zip(imgs, records)):
        x = margin+i*(pw+gap)
        d.line((x,201,x+pw,201), fill=RULE,width=1)
        d.text((x,213),ROMAN[i]+"   "+TITLES[i],font=font(28,"serif"),fill=INK)
        d.text((x+pw,220),f"t = {TIMES[i]:.2f}",font=font(16,"mono"),fill=MUTED,anchor="ra")
        sheet.paste(img.resize((pw,pw),Image.Resampling.LANCZOS),(x,266))
        d.text((x,757),"ROOT",font=font(13,"mono"),fill=MUTED)
        d.text((x+pw,757),"FIELD SHARE",font=font(13,"mono"),fill=MUTED,anchor="ra")
        for k,count in enumerate(meta["roots"]):
            base = x+k*160
            d.ellipse((base,791,base+14,805), fill=ed.inks[k],outline=INK,width=1)
            d.text((base+23,785),f"{'ABC'[k]}  {count*100/(size_label**2):.1f}%",font=font(17,"mono"),fill=INK)
        d.text((x,821),f"{meta['unresolved']} of {size_label**2:,} starts unresolved",font=font(16),fill=MUTED)
    d.line((margin,866,w-margin,866),fill=INK,width=2)
    letterspace(d,(margin,884),"TURN ABOUT THE ARRIVAL ROOT",14,2)
    for i,a in enumerate([-9,-3,0,3,9]):
        swatch = tuple(np.rint(tint(rgb(ed.inks[0]),np.array(a))).astype(int))
        d.rectangle((margin+39*i,928,margin+39*i+38,953),fill=swatch)
    d.text((margin+215,915),"Dark  /  clockwise",font=font(19),fill=INK)
    d.text((margin+215,945),"Light  /  counterclockwise",font=font(19),fill=INK)
    d.rectangle((650,898,670,918),fill=INK)
    d.text((684,893),"Unresolved start  /  white in the separate masks",font=font(19),fill=INK)
    d.text((650,943),f"Re, Im  ±{ed.half_window:g}     ·     {ed.steps} updates     ·     capture radius {ed.tolerance:g}",font=font(17,"mono"),fill=MUTED)
    return sheet


def trace_panel(ed, t, start):
    path = []
    roots = ed.at(t)
    ids, steps, angle = field([start],roots,ed.steps,ed.tolerance,trajectory=path)
    reached = int(ids[0])
    record = {"t": t, "root": "ABC"[reached] if reached >= 0 else None,
              "updates": len(path)-1, "angle_rad": float(angle[0]) if reached >= 0 else None,
              "points": [[z.real,z.imag] for z in path]}
    scale = 160 / (2 * ed.half_window)

    def xy(z):
        return (80+z.real*scale, 80-z.imag*scale)

    path_string = " ".join(f"{x:.4f},{y:.4f}" for x,y in map(xy,path))
    marks = []
    for j,r in enumerate(roots):
        x,y = xy(r)
        marks.append(f'<circle cx="{x:.3f}" cy="{y:.3f}" r="4.2" fill="{ed.inks[j]}" stroke="{INK}" stroke-width="1"/>')
    x,y = xy(start)
    label = "Unresolved" if reached < 0 else f'Root {record["root"]} · {record["angle_rad"]:+.2f} rad'
    dots = "".join(f'<circle cx="{a:.3f}" cy="{b:.3f}" r="1.4" fill="{MUTED}"/>' for a,b in map(xy,path[1:-1]))
    plot = f'''<div class="probe"><svg viewBox="0 0 160 160" role="img" aria-label="Orbit at time {t}, {label}">
    <path d="M 0 80 H 160 M 80 0 V 160" fill="none" stroke="{RULE}" stroke-dasharray="2 3"/>
    <polyline points="{path_string}" fill="none" stroke="{INK}" stroke-width="1.2"/>
    {dots}{"".join(marks)}<circle cx="{x:.3f}" cy="{y:.3f}" r="3.3" fill="{PAPER}" stroke="{INK}" stroke-width="1.5"/>
    </svg><div><code>t = {t:.2f}</code><br>{label}<br>{len(path)-1} updates</div></div>'''
    return record,plot


def make(out, ed, size, probe=None):
    out.mkdir(parents=True, exist_ok=True)
    if probe is None:
        probe = ed.half_window * complex(-11/36,17/36)
    if not np.isfinite(probe) or max(abs(probe.real),abs(probe.imag)) > ed.half_window:
        raise ValueError("probe must lie inside the field")
    imgs, records = [], []
    for i,t in enumerate(TIMES,1):
        img, mask, record = portrait(ed,t,size)
        img.save(out/f"plate-{i}.png", optimize=True)
        mask.save(out/f"mask-{i}.png", optimize=True)
        imgs.append(img)
        records.append(record)
    poster(ed,imgs,records).save(out/"triptych.png",optimize=True)
    report = {"size":size, "half_window":ed.half_window, "steps":ed.steps,"tolerance":ed.tolerance,
              "inks":ed.inks,"plates":[dict(t=t, positions=[[float(z.real),float(z.imag)] for z in ed.at(t)],
                                            **r) for t,r in zip(TIMES,records)]}
    (out/"counts.json").write_text(json.dumps(report,indent=2)+"\n")
    fields = []
    for i,r in enumerate(records,1):
        shares = "".join(f'<span><i style="--ink:{ed.inks[k]}"></i>{lab} {n*100/size**2:.1f}%</span>'
                         for k,(lab,n) in enumerate(zip("ABC",r["roots"])))
        fields.append(f'''<article><header><h2><small>{ROMAN[i-1]}</small>{TITLES[i-1]}</h2><code>t = {TIMES[i-1]:.2f}</code></header>
        <a class="field" href="plate-{i}.png" aria-label="Open full resolution plate {i}"><img src="plate-{i}.png" alt="Newton basins for exposure {i}"></a>
        <div class="shares">{shares}</div><p>{r["unresolved"]:,} of {size**2:,} starts unresolved · <a href="mask-{i}.png">Mask {ROMAN[i-1]}</a></p></article>''')
    page = (HERE/"room.html").read_text().replace("@FIELDS@", "".join(fields))
    trace = [trace_panel(ed,t,probe) for t in TIMES]
    (out/"orbits.json").write_text(json.dumps([r for r,_ in trace],indent=2)+"\n")
    page = page.replace("@TRACE@", "".join(p for _,p in trace)).replace("@START@",f"{probe.real:.4g} {probe.imag:+.4g}i")
    for tag, val in {"@STEPS@":ed.steps,"@TOL@":ed.tolerance,"@HALF@":ed.half_window,
                     "@A@":ed.inks[0],"@B@":ed.inks[1],"@C@":ed.inks[2]}.items():
        page = page.replace(tag,str(val))
    (out/"index.html").write_text(page)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--spec",type=Path,default=HERE/"edition.json")
    ap.add_argument("--size",type=int,default=512, help="32..1536 pixels per field")
    ap.add_argument("--probe", nargs=2, type=float, metavar=("RE", "IM"), help="trace one additional starting coordinate across all three plates")
    ap.add_argument("--out",type=Path,required=True,help="edition output directory")
    args=ap.parse_args()
    try:
        if not 32 <= args.size <= 1536:
            raise ValueError("size must be 32..1536")
        ed=Edition.load(args.spec)
        make(args.out,ed,args.size,complex(*args.probe) if args.probe else None)
    except (OSError,ValueError) as exc:
        ap.exit(2,f"edition: {exc}\n")
    print(args.out/"index.html")


if __name__=="__main__":
    main()
