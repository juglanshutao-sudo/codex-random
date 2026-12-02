"""Write the original score in MusicXML, with printable ties and a tempo map."""
import csv
from fractions import Fraction
from pathlib import Path
import sys
from xml.etree import ElementTree as ET

from organ import ROOT, midi, read_score
import json

RANKS = ["flute","principal","reed","bourdon"]
LABELS = ["Stopped flute","Principal","Narrow reed","Bourdon"]
TYPES = {16:("whole",False),12:("half",True),8:("half",False),6:("quarter",True),
         4:("quarter",False),3:("eighth",True),2:("eighth",False),1:("16th",False)}


def add(parent,tag,value=None,**attrs):
    item=ET.SubElement(parent,tag,attrs)
    if value is not None:
        item.text=str(value)
    return item


def note_value(measure,names,ticks):
    parts=[]
    while ticks:
        part=next(n for n in TYPES if n<=ticks)
        parts.append(part)
        ticks-=part
    for k,value in enumerate(parts):
        ties=(["stop"] if k>0 else [])+(["start"] if k<len(parts)-1 else [])
        for i,name in enumerate(names):
            note=add(measure,"note")
            if i:
                add(note,"chord")
            if name=="r":
                add(note,"rest")
            else:
                pitch=add(note,"pitch")
                add(pitch,"step",name[0])
                if len(name)==3:
                    add(pitch,"alter",{"#":1,"b":-1}[name[1]])
                add(pitch,"octave",name[-1])
            add(note,"duration",value)
            if name!="r":
                for tie in ties:
                    add(note,"tie",type=tie)
            add(note,"voice",1)
            name_type,dotted=TYPES[value]
            add(note,"type",name_type)
            if dotted:
                add(note,"dot")
            if ties and name!="r":
                marks=add(note,"notations")
                for tie in ties:
                    add(marks,"tied",type=tie)


def build(target):
    rows=list(csv.DictReader((ROOT/"score.tsv").open(),delimiter="\t"))
    score=ET.Element("score-partwise",{"version":"4.0"})
    add(add(score,"work"),"work-title","吸间 · Intake")
    add(add(score,"identification"),"creator","Reed Organ",type="composer")
    parts=add(score,"part-list")
    for k,(rank,label) in enumerate(zip(RANKS,LABELS),1):
        definition=add(parts,"score-part",id=f"P{k}")
        add(definition,"part-name",label)
        part=add(score,"part",id=f"P{k}")
        last_section,last_bpm=None,None
        for row in rows:
            m=add(part,"measure",number=row["bar"])
            if row["bar"]=="1":
                attrs=add(m,"attributes")
                add(attrs,"divisions",4)
                key=add(attrs,"key"); add(key,"fifths",0)
                time=add(attrs,"time"); add(time,"beats",4); add(time,"beat-type",4)
                clef=add(attrs,"clef")
                add(clef,"sign","F" if rank=="bourdon" else "G")
                add(clef,"line",4 if rank=="bourdon" else 2)
            if k==1:
                if last_section!=row["section"]:
                    add(add(add(m,"direction",placement="above"),"direction-type"),"rehearsal",row["section"])
                if last_bpm!=row["bpm"]:
                    d=add(m,"direction",placement="above")
                    metro=add(add(d,"direction-type"),"metronome")
                    add(metro,"beat-unit","quarter"); add(metro,"per-minute",row["bpm"])
                    add(d,"sound",tempo=row["bpm"])
            for token in row[rank].split():
                pitches,length=token.split("/")
                tick=Fraction(length)*4
                if tick.denominator!=1:
                    raise ValueError(f"MusicXML export supports quarter-beat grid, got {length}")
                note_value(m,pitches.split("+"),int(tick))
            last_section,last_bpm=row["section"],row["bpm"]
            if row is rows[-1]:
                add(add(m,"barline",location="right"),"bar-style","light-heavy")
    ET.indent(score)
    ET.ElementTree(score).write(target,encoding="utf-8",xml_declaration=True)
    verify(target)


def verify(path):
    """Read serialized notation and reassemble tied events before comparing."""
    notes,bars,_=read_score(ROOT/"score.tsv",json.loads((ROOT/"stops.json").read_text()))
    replay=[]
    sheet=ET.parse(path).getroot()
    tempi={}
    for rank,part in zip(RANKS,sheet.findall("part"),strict=True):
        for measure in part.findall("measure"):
            bar=int(measure.get("number"))
            cursor=0
            last=0
            open_notes={}
            for sound in measure.findall("./direction/sound"):
                tempi[bar]=float(sound.attrib["tempo"])
            for n in measure.findall("note"):
                ticks=int(n.findtext("duration"))
                start=last if n.find("chord") is not None else cursor
                if n.find("chord") is None:
                    cursor+=ticks
                    last=start
                pitch=n.find("pitch")
                if pitch is None:
                    continue
                token=pitch.findtext("step")+{"-1":"b","0":"","1":"#"}[pitch.findtext("alter","0")]+pitch.findtext("octave")
                key=midi(token)
                ties=[t.get("type") for t in n.findall("tie")]
                first=open_notes.pop(key) if "stop" in ties else start
                if "start" in ties:
                    open_notes[key]=first
                else:
                    b=bars[bar-1]
                    beat=60/b["bpm"]
                    replay.append((rank,key,round(b["start"]+first*beat/4,8),round((start+ticks-first)*beat/4,8)))
            assert cursor==16 and not open_notes
    expected=[(n.rank,n.midi,round(n.start,8),round(n.duration,8)) for n in notes]
    assert sorted(replay)==sorted(expected)
    bpm=None
    for b in bars:
        bpm=tempi.get(b["bar"],bpm)
        assert b["bpm"]==bpm
    print(f"MusicXML readback: {len(replay)} notes, {len(bars)} bars, {len(sheet.findall('part'))} parts.")

if __name__=="__main__":
    build(Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/"audio"/"intake.musicxml")
