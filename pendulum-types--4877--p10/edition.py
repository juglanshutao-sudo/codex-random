"""Set and print an edition from an explicit movement score; no dependencies."""
import argparse
import csv
import hashlib
import json
import math
import re
import sys
from pathlib import Path
from press import Sheet, pdf_book
from probe import xy

PAPER = "#f8f4e9"
INK = "#192e32"
MUTE = "#4c6564"
RULE = "#b8bbb0"
COLORS = ["#245359", "#b4502f", "#696086"]
ROMAN = ["I", "II", "III", "IV"]
BASE = Path(__file__).resolve().parent


def number(v, lo, hi):
    return type(v) in (int,float) and lo <= v <= hi and math.isfinite(v)


def validate(s):
    def need(test, reason):
        if not test:
            raise ValueError(reason)
    need(type(s) is dict, "score must be a JSON object")
    need(type(s.get("edition")) is str and re.fullmatch(r"[A-Za-z0-9-]{1,12}", s["edition"]), "edition: 1-12 ASCII letters, digits or hyphens")
    need(type(s.get("passages")) is int and s["passages"] == 3, "three passages required")
    need(type(s.get("sample_hz")) is int and 24 <= s["sample_hz"] <= 240, "sample_hz must be an integer in 24..240")
    phases = s.get("phase_proofs_deg")
    need(type(phases) is list and len(phases)==3 and all(number(p,-360,360) for p in phases) and len(set(phases))==3 and 0 in phases, "phase proofs need three distinct angles including 0")
    need(type(s.get("movements")) is list and len(s["movements"])==3, "exactly three movements required")
    for m in s["movements"]:
        need(type(m) is dict, "movement must be an object")
        need(type(m.get("name")) is str and re.fullmatch(r"[A-Za-z][A-Za-z -]{0,15}",m["name"]), "movement name: 1-16 ASCII letters, spaces or hyphens")
        for k,lo,hi in [("frequency_hz",.05,2),("amplitude",.05,1.5),("phase_deg",-360,360),("nominal_cycles",1,12)]:
            a = m.get(k)
            need(type(a) is list and len(a)==2 and all(number(v,lo,hi) for v in a), f"{k}: two finite numbers between {lo} and {hi}")
        need(all(type(k) is int for k in m["nominal_cycles"]), "nominal cycles must be integers")
        need(number(m.get("mode_angle_deg"),-180,180), "mode angle out of range")
        need(number(m.get("decay_per_s"),0,.3), "decay out of range")
        need(type(m.get("duration_s")) is int and 6<=m["duration_s"]<=90, "duration: integer in 6..90 s")
        need(s["sample_hz"]>=32*max(m["frequency_hz"]), "need at least 32 samples per fastest cycle")


def samples(m, hz, delta, duration=None):
    length = m["duration_s"] if duration is None else duration
    return [xy(m,i/hz,delta) for i in range(length*hz+1)]


def crossings(points, hz):
    result = []
    for i,((a,y),(b,z)) in enumerate(zip(points,points[1:])):
        if a < 0 <= b:
            q = -a/(b-a)
            result.append(((i+q)/hz, y+(z-y)*q))
    return result


def rule(s,x,y,x2,y2=None,color=RULE,w=.22):
    s.line([(x,y),(x2,y if y2 is None else y2)],color,w)


def frame(s, folio, edition, phase, token):
    s.line([(0,0),(297,0),(297,420),(0,420)],PAPER,fill=True)
    rule(s,17,19,280,color=INK,w=.4)
    s.text(17,16,"PENDULUM TYPES",3.4,"bold")
    s.text(107,16,"STUDIES IN DAMPED MOTION",3.15,"mono")
    s.text(246,16,f"PLATE  {folio:02d}/04",3.1,"mono")
    rule(s,17,397,280,color=INK,w=.4)
    s.text(17,404,f"EDITION {edition}  /  {token}",3.1,"mono")
    s.text(145,404,f"MODE B OFFSET  {phase:+g} deg",3.0,"mono")
    s.text(247,404,"297 x 420 MM",3.05,"mono")


def path_on(s, points, center, scale, color, w):
    s.line([(center[0]+px*scale,center[1]-py*scale) for px,py in points],color,w)


def plate(m,idx,spec,phase,token):
    hz = spec["sample_hz"]
    pts = samples(m,hz,phase)
    total = m["duration_s"]
    hits = crossings(pts,hz)
    s = Sheet(f"{m['name']} - Pendulum Types", "Three successive time layers of a damped two-mode oscillator above a register of rightward crossings.")
    frame(s,idx+1,spec["edition"],phase,token)
    s.text(17,39,f"GESTURE  {ROMAN[idx]}",3.6,"mono",MUTE)
    s.text(16,65,m["name"],min(25,175/len(m["name"])),"italic")
    a,b = m["nominal_cycles"]
    fa,fb = m["frequency_hz"]
    s.text(206,39,"NOMINAL CYCLES",3.1,"mono",MUTE)
    s.text(206,61,f"{a} : {b}",15,"book")
    rule(s,17,74,280)
    cx,cy=148.5,190
    max_x = max(abs(x) for x,_ in pts)
    max_y = max(abs(y) for _,y in pts)
    scale = min(102,125/max(max_x,1e-12),101/max(max_y,1e-12))
    rule(s,cx,83,cx,294,"#d9d9cc",.18)
    s.text(cx+2,86,"x = 0",2.8,"mono",MUTE)
    for j,col in enumerate(COLORS):
        start,end = round(j*(len(pts)-1)/3),round((j+1)*(len(pts)-1)/3)
        path_on(s,pts[start:end+1],(cx,cy),scale,col,.26)
    for t,y in hits:
        s.dot(cx,cy-y*scale,.48,INK)
    # Filled first point and open last point locate the beginning and end in a dense weave.
    s.dot(cx+pts[0][0]*scale,cy-pts[0][1]*scale,1.03,INK)
    x,y = pts[-1]
    s.dot(cx+x*scale,cy-y*scale,1.17,INK)
    s.dot(cx+x*scale,cy-y*scale,.70,PAPER)
    rule(s,17,303,280)
    s.text(17,314,"Passage score",8.8,"book")
    s.text(177,313,"Rightward crossings through x = 0",4,"italic",MUTE)
    x0,x1=18,279
    for j,col in enumerate(COLORS):
        l=x0+(x1-x0)*j/3
        r=x0+(x1-x0)*(j+1)/3
        rule(s,l,331,r,color=col,w=.65)
        s.text(l,325,f"{ROMAN[j]}  {total*j/3:g}-{total*(j+1)/3:g} s",3.4,"mono",col)
    for t,y in hits:
        x=x0+(x1-x0)*t/total
        j=min(2,int(t/(total/3)))
        rule(s,x,331,x,337,COLORS[j],.38)
    s.text(17,347,f"{len(hits)} rightward passages",4.15,"book")
    s.text(110,347,"Solid point: start     Open point: end",3.65,"sans",MUTE)
    rule(s,17,357,280)
    duration=a/fa
    slip=360*(fb*duration-b)
    def instrument(x,title,value):
        s.text(x,368,title,3.1,"mono",MUTE)
        s.text(x,381,value,5.45,"book")
    instrument(17,"MODE FREQUENCIES",f"{fa:g} / {fb:g} Hz")
    instrument(96,"DECAY RATE",f"{m['decay_per_s']:g} / s")
    instrument(158,"PHASE SLIP",f"{slip:+.2f} deg")
    instrument(227,"PER RETURN",f"{duration:.3f} s")
    return s,hits


def register(spec,phase,token):
    s=Sheet("Phase register - Pendulum Types","Each of nine studies overprints a reference start in grey with one fixed phase variation in red. The same eight-second window, dimensions and scale are used throughout.")
    frame(s,4,spec["edition"],phase,token)
    s.text(17,39,"OVERPRINT PROOFS",3.6,"mono",MUTE)
    s.text(16,65,"Phase register",22,"italic")
    s.text(18,81,"Keep both frequencies. Shift only the starting phase of mode B.",5.0,"book")
    proof_phases=spec["phase_proofs_deg"]
    centers=[72,153,234]
    window = min(8,*(m["duration_s"] for m in spec["movements"]))
    all_runs=[[samples(m,spec['sample_hz'],phase+offset,window) for offset in proof_phases] for m in spec['movements']]
    maxdim=max(max(abs(x),abs(y)) for row in all_runs for run in row for x,y in run)
    scale=min(28,33/maxdim)
    for x,delta in zip(centers,proof_phases):
        s.text(x-13,102,f"{delta:+g} deg",4,"mono")
    for i,(m,row) in enumerate(zip(spec["movements"],all_runs)):
        y=110+84*i
        rule(s,17,y,280)
        s.text(17,y+8,ROMAN[i],3.1,"mono",MUTE)
        s.text(17,y+16,m["name"],min(4.4,28/len(m["name"])),"italic")
        base = row[proof_phases.index(0)]
        for x,run in zip(centers,row):
            c=(x,y+41)
            path_on(s,base,c,scale,"#94988c",.40)
            path_on(s,run,c,scale,COLORS[1],.25)
            s.dot(x+run[0][0]*scale,c[1]-run[0][1]*scale,.72,INK)
    rule(s,17,362,280)
    rule(s,17,374,30,color="#94988c",w=.65)
    s.text(34,375,"Reference",4.2,"book")
    rule(s,82,374,95,color=COLORS[1],w=.65)
    s.text(99,375,"Shifted impression",4.2,"book")
    s.text(194,375,f"Window  0-{window} s",3.7,"mono")
    s.text(17,387,"The zero-degree impression lands on its reference. Each dot marks the release.",4.1,"italic",MUTE)
    return s


def edition(spec,phase,out):
    validate(spec)
    if not number(phase,-360,360):
        raise ValueError("phase must be finite and between -360 and 360 degrees")
    canonical = json.dumps([spec,float(phase) or 0.0],sort_keys=True,separators=(",",":")).encode()
    token = hashlib.sha256(canonical).hexdigest()[:8].upper()
    out.mkdir(parents=True,exist_ok=True)
    sheets=[]
    rows=[]
    for i,m in enumerate(spec["movements"]):
        sheet,events = plate(m,i,spec,phase,token)
        sheets.append(sheet)
        rows.extend((i+1,m["name"],f"{t:.8f}",f"{y:.8f}") for t,y in events)
    sheets.append(register(spec,phase,token))
    for i,sheet in enumerate(sheets,1):
        sheet.save_svg(out/f"plate-{i:02d}.svg")
    pdf_book(sheets,out/"pendulum-types.pdf")
    with (out/"crossings.csv").open("w",encoding="utf-8",newline="") as f:
        writer=csv.writer(f)
        writer.writerow(["plate","movement","time_s","gate_y_world"])
        writer.writerows(rows)
    return token


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--score",type=Path,default=BASE/"score.json")
    parser.add_argument("--out",type=Path,default=Path("reprint"))
    parser.add_argument("--phase",type=float,default=0,help="add degrees to mode B in all three gestures")
    args=parser.parse_args()
    try:
        token=edition(json.loads(args.score.read_text(encoding="utf-8")),args.phase,args.out)
    except (OSError,ValueError,RecursionError) as error:
        sys.exit(f"Edition error: {error}")
    print(f"{token}  {args.out/'pendulum-types.pdf'}  (4 A3 plates)")
