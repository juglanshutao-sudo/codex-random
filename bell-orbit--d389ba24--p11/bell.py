"""Compile a degree-based bell score into inspectable events and Standard MIDI."""
import argparse
import csv
import json
import shutil
import struct
import tempfile
from fractions import Fraction
from pathlib import Path
from xml.sax.saxutils import escape
from notation import musicxml

PPQ = 480

def integer(n, lo, hi, label):
    if type(n) != int or not lo <= n <= hi:
        raise ValueError(f"{label}: expected integer {lo}..{hi}, got {n!r}")
    return n

def text(value, label):
    if not isinstance(value, str) or not value.strip() or len(value) > 120 or any(ord(c)<32 for c in value):
        raise ValueError(f"{label}: expected a nonempty single-line name up to 120 characters")
    for char in value:
        code = ord(char)
        if 0xD800 <= code <= 0xDFFF or code in (0xFFFE, 0xFFFF):
            raise ValueError(f"{label}: U+{code:04X} cannot appear in an XML 1.0 name label")
    return value

def array(value, label, lo=1, hi=128):
    if not isinstance(value,list) or not lo <= len(value) <= hi:
        raise ValueError(f"{label}: expected {lo}..{hi} items")
    return value

def intervals(seq, label):
    seq = array(seq,label,1,12)
    for n in seq:
        integer(n,0,11,label)
    if seq != sorted(set(seq)) or seq[0] != 0:
        raise ValueError(f"{label}: begin with 0, use strictly increasing semitones")
    return seq

def duration(value):
    if type(value) not in (int,str):
        raise ValueError("beats require an integer or a fraction string")
    n = Fraction(value)*PPQ
    if n.denominator != 1 or not 0 < n <= 64*PPQ:
        raise ValueError("duration cannot be represented at 480 ticks/beat or exceeds 64 beats")
    return int(n)

def compile_score(d):
    text(d["title"],"title")
    bpm = integer(d["tempo"],20,300,"tempo")
    root = integer(d["tonic"],0,127,"tonic")
    scale = intervals(d["scale"],"scale")
    triad = intervals(d["triad"],"triad")
    if len(triad)!=3:
        raise ValueError("triad requires exactly three pitch classes")
    voices = array(d["voices"],"voices",2,9)
    chord = [(root+n)%12 for n in triad]
    for i,v in enumerate(voices):
        text(v["name"],"voice name")
        integer(v["velocity"],1,127,"velocity")
        integer(v["program"],0,127,"program")
        if i:
            low, high = array(v["range"],"range",2,2)
            integer(low,0,127,"low"); integer(high,low,127,"high")
            for pos in array(v["positions"],"positions"):
                if integer(pos,-12,12,"position")==0:
                    raise ValueError("positions must be signed nonzero ranks")
    if len(set(v['name'] for v in voices)) != len(voices):
        raise ValueError("voice names must be unique")
    motifs=d["motifs"]
    if not isinstance(motifs,dict) or not motifs:
        raise ValueError("motifs must be a nonempty object")
    for name, motif in motifs.items():
        text(name,"motif name")
        for item in array(motif,"motif",1,1024):
            degree, beats=array(item,"motif note",2,2)
            if degree is not None:
                integer(degree,-127,127,"degree")
            duration(beats)
    tracks=[[] for _ in voices]
    sections=[]
    tick=0
    for section in array(d["sections"],"sections",1,128):
        label=text(section["name"],"section name")
        name=text(section["motif"],"motif")
        if name not in motifs:
            raise ValueError(f"unknown motif {name}")
        shift=integer(section.get("shift",0),-127,127,"shift")
        for opt in ("invert","retrograde"):
            if type(section.get(opt,False)) != bool:
                raise ValueError(f"{opt} must be boolean")
        sections.append((tick,label))
        motif=motifs[name][::-1] if section.get("retrograde") else motifs[name]
        sounded=0
        for j,(deg,beats) in enumerate(motif,1):
            ticks=duration(beats)
            if deg is not None:
                degree=shift+(-deg if section.get("invert") else deg)
                octv,k=divmod(degree,len(scale))
                m=integer(root+12*octv+scale[k],0,127,f"{label} note {j}")
                for i,v in enumerate(voices):
                    pitch=m
                    pos=0
                    if i:
                        pattern=v["positions"]
                        pos=pattern[sounded%len(pattern)]
                        low,high=v["range"]
                        candidates=[p for p in range(low,high+1) if p%12 in chord and (p-m)*pos>0]
                        if pos<0:
                            candidates.reverse()
                        if len(candidates)<abs(pos):
                            raise ValueError(f"{label} note {j}, {v['name']}: rank {pos} unavailable for pitch {m} in {low}..{high}")
                        pitch=candidates[abs(pos)-1]
                    tracks[i].append((tick,ticks,pitch,v["velocity"],len(sections),pos))
                sounded+=1
            tick+=ticks
    if not any(tracks):
        raise ValueError("score contains only rests")
    return tracks,sections,tick

def vlq(x):
    if not 0 <= x < 2**28:
        raise ValueError("MIDI delta out of bounds")
    b=[x&127]
    while x>127:
        x >>= 7
        b.append(128|(x&127))
    return bytes(reversed(b))

def meta(kind,data):
    return b'\xff'+bytes([kind])+vlq(len(data))+data

def track(messages,end):
    out=bytearray()
    last=0
    for tick,payload in messages:
        out.extend(vlq(tick-last)+payload)
        last=tick
    out.extend(vlq(end-last)+meta(47,b''))
    return b'MTrk'+struct.pack('>I',len(out))+out

def midi(d,tracks,sections,end):
    conductor=[(0,meta(3,d["title"].encode())),(0,meta(81,round(60000000/d["tempo"]).to_bytes(3,'big')))]
    conductor.extend((tick,meta(6,name.encode())) for tick,name in sections)
    chunks=[track(conductor,end)]
    for c,(voice,notes) in enumerate(zip(d["voices"],tracks)):
        messages=[(0,meta(3,voice["name"].encode())),(0,bytes([192+c,voice["program"]]))]
        for start,length,pitch,vel,_,_ in notes:
            messages.extend([(start,bytes([144+c,pitch,vel])),(start+length,bytes([128+c,pitch,0]))])
        chunks.append(track(messages,end))
    return b'MThd'+struct.pack('>IHHH',6,1,len(chunks),PPQ)+b''.join(chunks)

def diagram(d,tracks,sections,end):
    pitches=[n[2] for ns in tracks for n in ns]
    bottom,top=min(pitches)-2,max(pitches)+2
    width=1020
    h=max(210,(top-bottom+1)*8)
    palette=['#315b76','#b34c25','#6a723d','#9a4972','#503774','#774418','#296d65','#555555','#411838']
    parts=[f'<svg xmlns="http://www.w3.org/2000/svg" width="1100" height="{h+125}" viewBox="0 0 1100 {h+125}">',
           '<rect width="100%" height="100%" fill="#f9f4e7"/>',
           f'<text x="42" y="35" font-size="24" font-family="serif">{escape(d["title"])}</text>']
    for i,v in enumerate(d["voices"]):
        parts.append(f'<text x="{42+width*i/len(tracks):.1f}" y="57" font-size="13" fill="{palette[i]}">{escape(v["name"])}</text>')
    x=lambda tick:42+width*tick/end
    y=lambda p:90+h*(top-p)/(top-bottom)
    for pitch in range(bottom,top+1):
        if pitch%12==0:
            parts.append(f'<path d="M42 {y(pitch):.1f}h{width}" stroke="#cfc8b6"/><text x="8" y="{y(pitch)+4:.1f}" font-size="11">C{pitch//12-1}</text>')
    for tick,name in sections:
        parts.append(f'<path d="M{x(tick):.1f} 80v{h+12}" stroke="#cfc8b6"/><text x="{x(tick)+2:.1f}" y="77" font-size="11">{escape(name)}</text>')
    for i,notes in reversed(list(enumerate(tracks))):
        for start,ticks,pitch,*_ in notes:
            parts.append(f'<rect x="{x(start):.2f}" y="{y(pitch)-2+(i%3):.2f}" width="{max(.2,width*ticks/end-.8):.2f}" height="3" fill="{palette[i]}"/>')
    return '\n'.join(parts+['</svg>'])

def build(src,out):
    if out.exists():
        raise ValueError("output already exists; choose a new directory")
    d=json.loads(src.read_text(encoding='utf-8'))
    tracks,sections,end=compile_score(d)
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        target=Path(tmp)/'bundle'
        target.mkdir()
        (target/'score.mid').write_bytes(midi(d,tracks,sections,end))
        (target/'score.svg').write_text(diagram(d,tracks,sections,end),encoding='utf-8')
        musicxml(d,tracks,sections,end,PPQ).write(target/'score.musicxml', encoding='utf-8', xml_declaration=True)
        shutil.copyfile(src,target/'recipe.json')
        with (target/'events.csv').open('w',newline='',encoding='utf-8') as f:
            writer=csv.writer(f)
            writer.writerow(['track','start_tick','duration_ticks','pitch','velocity','section','rank'])
            for v,ns in zip(d['voices'],tracks):
                writer.writerows((v['name'],*note) for note in ns)
        target.rename(out)
    print(f"{len(tracks)} voices, {sum(map(len,tracks))} notes, {end/PPQ:g} beats")

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('recipe',type=Path)
    parser.add_argument('out',type=Path)
    args=parser.parse_args()
    try:
        build(args.recipe,args.out)
    except (ValueError,KeyError,OSError,TypeError,ZeroDivisionError,AttributeError) as e:
        parser.exit(2,f"bell: {e}\n")
