"""Printable midsection plate with a common scale and a static station key."""
import math
import textwrap
from html import escape


def fmt(value, signed=False, precision=5):
    if value == 0:
        return "0"
    return format(value, ("+" if signed else "") + f".{precision}g")


def flow_scale(values):
    positive, negative = max(0, max(values)), min(0, min(values))
    if positive == negative:
        return [0, 1]
    scale = max(abs(positive), abs(negative))
    # Select a 1, 2 or 5 tick interval in the units of the observations.
    raw = ((positive / scale - negative / scale) / 4) * scale
    if raw <= 0:
        return sorted({negative, 0, positive})
    base = 10.0 ** math.floor(math.log10(raw))
    if not base:
        return sorted({negative, 0, positive})
    step = next((v for v in (1, 2, 5, 10) if v >= raw / base), 10) * base
    if not math.isfinite(step):
        return sorted({negative, 0, positive})
    ticks = [i * step for i in range(math.floor(negative/step), math.ceil(positive/step)+1)]
    return ticks if all(map(math.isfinite, ticks)) else sorted({negative, 0, positive})


def draw(meta, stations, summary, units):
    ordered = sorted(stations, key=lambda s:s["position"])
    n = len(ordered)
    keys = [f"{i + 1:02d}" for i in range(n)]
    # Facing page columns retain full identifiers by wrapping them as needed.
    half = (n+1)//2
    columns = [list(range(half)), list(range(half,n))]
    def id_lines(i):
        return textwrap.wrap(ordered[i]["station"], 12, break_on_hyphens=False) or [""]
    def row_height(i):
        return 23 + (len(id_lines(i))-1)*14
    ledger_top = 825
    bottom = ledger_top + max(sum(row_height(i) for i in col) for col in columns)
    height = bottom + 60
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="960" height="{height}" viewBox="0 0 960 {height}" role="img" aria-labelledby="title desc">',
             '<title id="title">Midsection discharge and station register</title>',
             '<desc id="desc">Depth profile and signed station discharge share a tape axis. Numbered position keys match the printed register, which gives station ID, tape position, depth and signed flow.</desc>',
             f'<rect width="960" height="{height}" fill="#fbfaf5"/>',
             '<style>text{font-family:"DejaVu Sans",sans-serif;fill:#18332f}.heading{font-family:Georgia,serif;font-weight:bold}.small{font-size:13px}.kicker{font-size:12px;font-weight:bold;letter-spacing:1.3px}.value{font-size:26px;font-weight:bold}.mono{font-family:"DejaVu Sans Mono",monospace}.neg{fill:#9c3625;font-weight:bold}</style>']
    def label(x,y,value,size=14,anchor="start",css=""):
        parts.append(f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size}" text-anchor="{anchor}" class="{css}">{escape(str(value))}</text>')
    def line(x1,y1,x2,y2,color="#bbc9c4",width=1):
        parts.append(f'<path d="M{x1:.2f} {y1:.2f}L{x2:.2f} {y2:.2f}" fill="none" stroke="{color}" stroke-width="{width}"/>')
    def rect(x,y,w,h,color):
        parts.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{max(0,w):.2f}" height="{max(0,h):.2f}" fill="{color}"/>')
    def short(value, length):
        return value if len(value) <= length else value[:length-1] + "…"

    label(48,35,"FIELD HYDROLOGY  /  DISCHARGE MEASUREMENT",css="kicker")
    label(912,35,short(meta["date"],20),anchor="end",css="small")
    line(48,50,912,50,"#31534d",2)
    label(48,95,short(meta["site"],39),37,css="heading")
    label(48,123,"Measurement "+short(meta["measurement"],45)+"   ·   Midsection method",15)
    metrics = [("NET DISCHARGE",summary["net_flow"],units["flow"]),("WET AREA",summary["area"],units["area"]),
               ("WATER WIDTH",summary["width"],units["length"]),("VERTICALS",n,"")]
    for i,(title,value,unit) in enumerate(metrics):
        x=48+i*223
        label(x,165,title,css="kicker")
        label(x,199,fmt(value)+" "+unit,css="value")
    line(48,220,912,220)
    label(48,250,"Cross section",22,css="heading")
    label(912,250,"Depth ("+units["length"]+")  ·  vertical scale expanded",anchor="end",css="small")
    left,right = 94,880
    lo,hi=ordered[0]["position"],ordered[-1]["position"]
    def tx(x):
        return left+(right-left)*((x-lo)/(hi-lo))
    deep=max(s["depth"] for s in ordered)
    top,pond=290,106
    for f in (0,.5,1):
        y=top+pond*f
        line(left,y,right,y)
        label(left-10,y+4,fmt(deep*f),anchor="end",css="small")
    for s in ordered:
        a,b=tx(s["lower"]),tx(s["upper"])
        rect(a,top,b-a,pond*(s["depth"]/deep),"#b5d6cf")
        line(a,top,a,top+pond*(s["depth"]/deep),"#fbfaf5")
    points=" ".join(f'{tx(s["position"]):.2f},{top+pond*(s["depth"]/deep):.2f}' for s in ordered)
    parts.append(f'<polyline points="{points}" stroke="#23594f" fill="none" stroke-width="2"/>')
    line(left,top,right,top,"#27665a",2)
    label(left,280,ordered[0]["bank"].capitalize()+" bank",css="small")
    label(right,280,ordered[-1]["bank"].capitalize()+" bank",anchor="end",css="small")

    label(48,433,"Flow by vertical",22,css="heading")
    label(912,433,"Signed discharge ("+units["flow"]+")  ·  downstream positive",anchor="end",css="small")
    ticks=flow_scale([s["flow"] for s in ordered])
    magnitude=max(abs(ticks[0]),abs(ticks[-1]))
    def fy(q):
        return 457+107*((ticks[-1]/magnitude-q/magnitude)/(ticks[-1]/magnitude-ticks[0]/magnitude))
    zero=fy(0)
    for t in ticks:
        y=fy(t)
        line(left,y,right,y)
        label(left-10,y+4,fmt(t,True),anchor="end",css="small")
    for s in ordered:
        a,b=tx(s["lower"]),tx(s["upper"])
        y=fy(s["flow"])
        rect(a,min(zero,y),max(.2,b-a-1),abs(zero-y),"#20665a" if s["flow"]>=0 else "#a64a35")
    line(left,zero,right,zero,"#253d36")
    # Fan out close marks to evenly spaced printed keys. Dense surveys use
    # consecutive key ranges; individual positions remain in the register.
    group_size=max(1,math.ceil(n/35))
    groups=[range(i,min(i+group_size,n)) for i in range(0,n,group_size)]
    if group_size>1:
        group_size=math.ceil(n/14)
        groups=[range(i,min(i+group_size,n)) for i in range(0,n,group_size)]
    for j,group in enumerate(groups):
        start,end=group[0],group[-1]
        x=(tx(ordered[start]["position"])+tx(ordered[end]["position"]))/2
        labx=left+(right-left)*j/max(1,len(groups)-1)
        if start != end:
            line(tx(ordered[start]["position"]),575,tx(ordered[end]["position"]),575,"#577c71",2)
        line(x,575,labx,592,"#79968c")
        key=keys[start] if start==end else keys[start]+"–"+keys[end]
        label(labx,606,key,11,anchor="middle",css="mono")
    label(48,606,"KEY",css="kicker")
    label(24,638,"TAPE",css="kicker")
    for f in (0,.25,.5,.75,1):
        v=lo*(1-f)+hi*f
        line(tx(v),616,tx(v),622,"#34534b")
        label(tx(v),639,fmt(v)+" "+units["length"],anchor="middle",css="small")
    line(48,661,912,661)
    label(48,694,"Station register",24,css="heading")
    label(912,692,"Keys follow increasing tape position",anchor="end",css="small")
    label(48,722,"Match the numbered mark to its field station. Flow is signed; negative values indicate upstream water.",css="small")
    label(48,746,"Position and depth use "+units["length"]+". Read the signed contribution in "+units["flow"]+".",css="small")
    for col,indices in enumerate(columns):
        x=48+col*448
        line(x,770,x+416,770,"#31534d")
        offsets=[0,33,200,284,416]
        for k,title in enumerate(("KEY","STATION","POSITION","DEPTH","FLOW")):
            label(x+offsets[k],792,title,11,anchor="start" if k<2 else "end",css="kicker")
        y=ledger_top
        for idx in indices:
            s=ordered[idx]
            vals=[keys[idx],id_lines(idx)[0],fmt(s["position"],precision=12),
                  fmt(s["depth"],precision=12),fmt(s["flow"],True,12)]
            for k,value in enumerate(vals):
                # Fit numbers rather than truncating the same 12 digits as the CSV.
                col_width=(None,94,68,77,125)[k]
                fs=12 if col_width is None else min(12,col_width/(max(1,len(value))*.61))
                css="mono neg" if k==4 and s["flow"]<0 else "mono"
                label(x+offsets[k],y,value,fs,"start" if k<2 else "end",css)
            for j,sub in enumerate(id_lines(idx)[1:],start=1):
                label(x+offsets[1],y+j*14,sub,12,css="mono")
            y+=row_height(idx)
            line(x,y-16,x+416,y-16,"#d5dcd6")
    line(48,bottom+13,912,bottom+13)
    label(48,bottom+39,"Shaded blocks are the assigned subareas. The bed line joins soundings. Source lines and flags are in stations.csv.",css="small")
    parts.append('</svg>')
    return "\n".join(parts)+"\n"
