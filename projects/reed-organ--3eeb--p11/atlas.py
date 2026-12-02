"""Draw the score/pressure alignment from a saved take, using its frozen metadata."""
import csv
from itertools import groupby
import json
import math
from pathlib import Path
from xml.sax.saxutils import escape


def draw(folder):
    with (folder/"pressure.csv").open() as stream:
        rows=list(csv.DictReader(stream))
    record=json.loads((folder/"registration.json").read_text())
    if "notes" not in record:
        raise ValueError("this take predates score snapshots; re-render the score with organ.py")
    duration=record["frames"]/record["rate"]
    left,right=150,1185
    height=306+63*len(record["ranks"])
    title=escape(record["title"])
    def sx(t):
        return left+t/duration*(right-left)
    values=[float(r[k]) for r in rows for k in ["pump_target","relative_pressure"]]
    lower=math.floor((min(values)-.035)*4)/4
    upper=math.ceil((max(values)+.035)*4)/4
    def sy(p):
        return 215-(p-lower)/(upper-lower)*91
    doc=[f'<svg xmlns="http://www.w3.org/2000/svg" width="1220" height="{height}" viewBox="0 0 1220 {height}" role="img" aria-labelledby="title desc">',
         f'<title id="title">{title} · score and wind chest</title><desc id="desc">The finite shared pressure and all written ranks on a common seconds axis.</desc>',
         f'<rect width="1220" height="{height}" fill="#f7f3e9"/>',
         '<defs><clipPath id="headline"><rect x="35" y="13" width="716" height="50"/></clipPath></defs>',
         f'<g font-family="Georgia,serif" fill="#1f302a"><text x="38" y="54" font-size="39" clip-path="url(#headline)">{title}</text>',
         '<text x="38" y="79" font-size="15">Score &amp; wind chest</text></g>',
         '<g font-family="system-ui,sans-serif" fill="#263930">']
    groups=[(next(group)["start"],name) for name,group in groupby(record["bars"],lambda b:b["section"])]
    for i,(start,label) in enumerate(groups):
        x=sx(start)
        next_start=groups[i+1][0] if i+1<len(groups) else duration
        width=max(0,sx(next_start)-x-4)
        doc.append(f'<defs><clipPath id="s{i}"><rect x="{x:.1f}" y="86" width="{width:.1f}" height="26"/></clipPath></defs>')
        doc.append(f'<text x="{x+4:.1f}" y="107" font-size="15" font-weight="600" clip-path="url(#s{i})">{escape(label)}</text><path d="M{x:.1f} 115 V{height-72}" stroke="#94988c" stroke-dasharray="3 6"/>')
    doc.append('<text x="38" y="157" font-size="14">Wind chest</text><text x="38" y="177" font-size="11">relative pressure</text>')
    for p in [lower,(lower+upper)/2,upper]:
        y=sy(p)
        doc.append(f'<path d="M{left} {y:.2f} H{right}" stroke="#d6d5c7"/><text x="143" y="{y+4:.2f}" text-anchor="end" font-size="10">{p:.2f}</text>')
    for key,color,dash in [('pump_target','#888a77',' stroke-dasharray="6 4"'),('relative_pressure','#9c482f','')]:
        pts=" ".join(f'{sx(min(duration,float(r["seconds"]))):.1f},{sy(float(r[key])):.1f}' for r in rows)
        doc.append(f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="2.2"{dash}/>')
    doc.append('<path d="M780 55h37" stroke="#9c482f" stroke-width="3"/><text x="825" y="59" font-size="12">Shared pressure</text><path d="M980 55h37" stroke="#888a77" stroke-dasharray="6 4"/><text x="1024" y="59" font-size="12">Treadle target</text>')
    colors=['#377e7b','#825f31','#a24834','#4c6156']
    for k,rank in enumerate(record["ranks"]):
        top=235+63*k
        ns=[n for n in record["notes"] if n["rank"]==rank]
        doc.append(f'<text x="38" y="{top+21}" font-size="16">{escape(rank.title())}</text><path d="M{left} {top+47} H{right}" stroke="#d6d5c7"/>')
        if not ns:
            doc.append(f'<text x="38" y="{top+39}" font-size="10">rests throughout</text>')
            continue
        lo,hi=min(n["midi"] for n in ns),max(n["midi"] for n in ns)
        doc.append(f'<text x="38" y="{top+39}" font-size="10">MIDI {lo}–{hi}</text>')
        for n in ns:
            y=top+38-(n["midi"]-lo)/max(hi-lo,1)*33
            x=sx(n["start"])
            end=sx(n["start"]+n["duration"])
            doc.append(f'<path class="note" d="M{x:.2f} {y:.1f} H{max(x,end-1):.2f}" stroke="{colors[k%len(colors)]}" stroke-width="4" stroke-linecap="butt"/>')
    order=10**math.floor(math.log10(duration/8))
    step=next(s*order for s in [1,2,5,10] if s*order>=duration/10)
    for i in range(math.ceil(duration/step)):
        t=i*step
        doc.append(f'<text x="{sx(t):.1f}" y="{height-47}" text-anchor="middle" font-size="12">{t:g}s</text>')
    doc.append(f'<text x="38" y="{height-19}" font-size="12">Horizontal length gives notated duration. Each rank has its own pitch scale.</text></g></svg>')
    (folder/"atlas.svg").write_text("\n".join(doc)+"\n")
if __name__=="__main__":
    import sys
    try:
        draw(Path(sys.argv[1]))
    except (OSError,ValueError,KeyError) as exc:
        sys.exit(f"error: {exc}")
