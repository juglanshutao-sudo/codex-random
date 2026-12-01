"""Draw a score/pressure alignment from the recorded movement. No plotting package."""
import csv
import json
from pathlib import Path
import math
from xml.sax.saxutils import escape
from organ import ROOT, RATE, read_score

def draw(folder):
    rows=list(csv.DictReader((folder/"pressure.csv").open()))
    record=json.loads((folder/"registration.json").read_text())
    stops=json.loads((ROOT/"stops.json").read_text())
    notes,bars,_=read_score(ROOT/"score.tsv",stops)
    d=record["frames"]/RATE
    left,right=150,1185
    def sx(t):
        return left+t/d*(right-left)
    def sy(p):
        return 220-(p-.4)*127
    doc=['<svg xmlns="http://www.w3.org/2000/svg" width="1220" height="558" viewBox="0 0 1220 558" role="img" aria-labelledby="title desc">',
         '<title id="title">Intake · score and wind chest</title><desc id="desc">Three sections, the finite shared pressure, and four ranks on a common seconds axis. Horizontal strokes mark sounding written notes.</desc>',
         '<rect width="1220" height="558" fill="#f7f3e9"/>',
         '<g font-family="Georgia,serif" fill="#1f302a"><text x="38" y="54" font-size="39">Intake</text>',
         '<text x="38" y="79" font-size="15">Score &amp; wind chest</text></g>',
         '<g font-family="system-ui,sans-serif" fill="#263930">']
    for start, caption in [(0,'I  /  Intake'),(bars[4]["start"],'II  /  Bellows'),(bars[9]["start"],'III  /  Afterwind')]:
        x=sx(start)
        doc.append(f'<text x="{x+4:.1f}" y="107" font-size="15" font-weight="600">{caption}</text><path d="M{x:.1f} 115 V486" stroke="#94988c" stroke-dasharray="3 6"/>')
    doc.append('<text x="38" y="157" font-size="14">Wind chest</text><text x="38" y="177" font-size="11">relative pressure</text>')
    for p in [.5,.75,1]:
        y=sy(p)
        doc.append(f'<path d="M{left} {y:.2f} H{right}" stroke="#d6d5c7"/><text x="143" y="{y+4:.2f}" text-anchor="end" font-size="10">{p:.2f}</text>')
    for key,color,dash in [('pump_target','#888a77',' stroke-dasharray="6 4"'),('relative_pressure','#9c482f','')]:
        pts=" ".join(f'{sx(float(r["seconds"])):.1f},{sy(float(r[key])):.1f}' for r in rows)
        doc.append(f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="2.2"{dash}/>')
    doc.append('<path d="M780 55h37" stroke="#9c482f" stroke-width="3"/><text x="825" y="59" font-size="12">Shared pressure</text><path d="M980 55h37" stroke="#888a77" stroke-dasharray="6 4"/><text x="1024" y="59" font-size="12">Treadle target</text>')
    for k,(rank,color) in enumerate(zip(stops,['#377e7b','#825f31','#a24834','#4c6156'])):
        top=235+63*k
        ns=[n for n in notes if n.rank==rank]
        lo,hi=min(n.midi for n in ns),max(n.midi for n in ns)
        doc.append(f'<text x="38" y="{top+21}" font-size="16">{escape(rank.title())}</text><text x="38" y="{top+39}" font-size="10">MIDI {lo}–{hi}</text><path d="M{left} {top+47} H{right}" stroke="#d6d5c7"/>')
        for n in ns:
            y=top+38-(n.midi-lo)/max(hi-lo,1)*33
            doc.append(f'<path d="M{sx(n.start):.2f} {y:.1f} H{sx(n.start+n.duration)-1:.2f}" stroke="{color}" stroke-width="4" stroke-linecap="butt"/>')
    for t in range(0,math.ceil(d),5):
        doc.append(f'<text x="{sx(t):.1f}" y="511" text-anchor="middle" font-size="12">{t}s</text>')
    doc.append('<text x="38" y="539" font-size="12">Horizontal length gives notated duration. Each rank has its own pitch scale.</text></g></svg>')
    (folder/"atlas.svg").write_text("\n".join(doc)+"\n")
if __name__=="__main__":
    import sys
    draw(Path(sys.argv[1]))
