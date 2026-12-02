"""Self-contained, printable section plate. All x-coordinates share one scale."""
from html import escape


def draw(meta, stations, summary, units):
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="960" height="695" viewBox="0 0 960 695" role="img" aria-labelledby="title desc">',
             '<title id="title">Midsection discharge transect</title>',
             '<desc id="desc">Stations along the measurement tape, represented by depth rectangles and signed discharge bars. Quantities and source lines are in stations.csv.</desc>',
             '<rect width="960" height="695" fill="#fbfaf5"/>',
             '<style>text{font-family:"DejaVu Sans",sans-serif;fill:#18332f}.heading{font-family:Georgia,serif;font-weight:bold}.small{font-size:13px}.kicker{font-size:12px;font-weight:bold;letter-spacing:1.4px}.value{font-size:26px;font-weight:bold}.rule{stroke:#b8c5be;stroke-width:1}</style>']
    def label(x, y, value, size=14, anchor="start", css=""):
        parts.append(f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size}" text-anchor="{anchor}" class="{css}">{escape(str(value))}</text>')
    def line(x1,y1,x2,y2,color="#bbc9c4",width=1):
        parts.append(f'<path d="M{x1:.2f} {y1:.2f}L{x2:.2f} {y2:.2f}" fill="none" stroke="{color}" stroke-width="{width}"/>')
    def rect(x,y,w,h,color):
        parts.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{max(0,w):.2f}" height="{max(0,h):.2f}" fill="{color}"/>')
    def short(value, length):
        return value if len(value) <= length else value[:length-1] + "…"
    def fmt(value):
        return f"{value:.5g}"

    label(56,36,"FIELD HYDROLOGY  /  DISCHARGE MEASUREMENT",css="kicker")
    label(904,36,short(str(meta["date"]),20),anchor="end",css="small")
    line(56,50,904,50,"#31534d",2)
    label(56,96,short(meta["site"],39),37,css="heading")
    label(56,123,"Measurement "+short(meta["measurement"],45)+"   ·   Midsection method",15)
    metrics = [("NET DISCHARGE",summary["net_flow"],units["flow"]),("WET AREA",summary["area"],units["area"]),
               ("WATER WIDTH",summary["width"],units["length"]),("VERTICALS",summary["stations"],"")]
    for i,(title,value,unit) in enumerate(metrics):
        x=56+i*220
        label(x,167,title,css="kicker")
        label(x,202,fmt(value)+" "+unit,css="value")
    line(56,225,904,225)
    label(56,257,"Cross section",22,css="heading")
    label(904,257,"Depth (" + units["length"] + ")  ·  vertical scale expanded",anchor="end",css="small")
    left,right = 94,876
    ordered=sorted(stations,key=lambda s:s["position"])
    lo,hi=ordered[0]["position"],ordered[-1]["position"]
    def tx(x):
        return left+(right-left)*(x-lo)/(hi-lo)
    deep=max(s["depth"] for s in ordered)
    top, pond = 300,117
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
    label(left,288,ordered[0]["bank"].capitalize()+" bank",css="small")
    label(right,288,ordered[-1]["bank"].capitalize()+" bank",anchor="end",css="small")
    label(56,470,"Flow by vertical",22,css="heading")
    label(904,470,"Signed discharge (" + units["flow"] + ")",anchor="end",css="small")
    maximum=max(abs(s["flow"]) for s in ordered) or 1
    positive=max(0,max(s["flow"] for s in ordered))
    negative=max(0,-min(s["flow"] for s in ordered))
    span=positive+negative or maximum
    zero=504+75*(positive/span)
    for s in ordered:
        a,b=tx(s["lower"]),tx(s["upper"])
        height=75*(s["flow"]/span)
        rect(a,min(zero,zero-height),max(0,b-a-1),abs(height),"#20665a" if height>=0 else "#a64a35")
    line(left,zero,right,zero,"#253d36")
    label(left-10,zero+4,"0",anchor="end",css="small")
    for f in (0,.25,.5,.75,1):
        v=lo*(1-f)+hi*f
        line(tx(v),589,tx(v),594,"#34534b")
        label(tx(v),614,fmt(v),anchor="middle",css="small")
    label((left+right)/2,638,"Tape position ("+units["length"]+")",anchor="middle",css="small")
    line(56,655,904,655)
    label(56,678,"Depth blocks show the area assigned to each vertical. The line joins the observed bed elevations.",css="small")
    parts.append('</svg>')
    return "\n".join(parts)+"\n"
