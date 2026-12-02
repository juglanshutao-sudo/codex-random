"""Strict project file reader. Notes use scientific pitch notation (C4 = MIDI 60)."""
from dataclasses import dataclass
import json
from pathlib import Path
import re

from engine import Button, Event, Limits


def label(value, field):
    if not isinstance(value, str) or not value.strip() or not value.isprintable():
        raise ValueError(f"{field} must be nonempty printable text")
    return value


def integer(value, lo, hi, field):
    if type(value) is not int or not lo <= value <= hi:
        raise ValueError(f"{field} must be an integer in {lo}..{hi}")
    return value


def obj(value, required, optional, field):
    if not isinstance(value, dict):
        raise ValueError(f"{field} must be an object")
    missing = required - value.keys()
    unknown = value.keys() - required - optional
    if missing or unknown:
        raise ValueError(f"{field}: missing {sorted(missing)}, unknown {sorted(unknown)}")
    return value


def array(value, maximum, field):
    if not isinstance(value, list) or not 1 <= len(value) <= maximum:
        raise ValueError(f"{field} must contain 1..{maximum} entries")
    return value


def pitch(text):
    match = re.fullmatch(r"([A-G])([#b]?)(-1|[0-9])", text) if isinstance(text,str) else None
    if not match:
        raise ValueError(f"invalid pitch {text!r}, expected e.g. C4, F#4 or Bb4")
    name, accidental, octave = match.groups()
    midi = 12*(int(octave)+1) + dict(C=0,D=2,E=4,F=5,G=7,A=9,B=11)[name] + {"":0,"#":1,"b":-1}[accidental]
    return integer(midi,0,127,f"pitch {text!r}")


def read_json(path):
    def unique(pairs):
        out = {}
        for key, value in pairs:
            if key in out:
                raise ValueError(f"duplicate JSON key {key!r}")
            out[key] = value
        return out
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=unique)


@dataclass
class Layout:
    name: str
    rows: list[str]
    buttons: list[Button]


@dataclass
class Score:
    title: str
    tempo: int
    ticks_per_beat: int
    limits: Limits
    phrases: list[str]
    events: list[Event]
    spellings: list[str]


def read_layout(path):
    data = obj(read_json(path), {"name","rows"}, set(), "layout")
    name = label(data["name"],"layout name")
    names, buttons = [], []
    for i, row in enumerate(array(data["rows"],8,"rows")):
        obj(row, {"name","buttons"}, set(), f"row {i+1}")
        row_name = label(row["name"], "row name")
        if row_name in names:
            raise ValueError(f"duplicate row name {row_name!r}")
        names.append(row_name)
        for number, pair in enumerate(array(row["buttons"],32,"buttons"),1):
            if not isinstance(pair,list) or len(pair)!=2:
                raise ValueError(f"{row_name} button {number} needs [push, pull] pitches")
            buttons.append(Button(i, number, pitch(pair[0]), pitch(pair[1])))
    return Layout(name,names,buttons)


def read_score(path):
    data = obj(read_json(path),{"title","tempo","ticks_per_beat","limits","phrases"},set(),"score")
    title = label(data["title"],"title")
    tempo = integer(data["tempo"],20,300,"quarter notes per minute")
    tpb = integer(data["ticks_per_beat"],1,24,"ticks_per_beat")
    cfg = obj(data["limits"], {"capacity","start_air","max_reach"}, {"max_reversals"}, "limits")
    cap = integer(cfg["capacity"],1,256,"capacity")
    limits = Limits(cap, integer(cfg["start_air"],0,cap,"start_air"),
                    integer(cfg["max_reach"],0,40,"max_reach"),
                    integer(cfg.get("max_reversals",1024),0,1024,"max_reversals"))
    names, events, spellings = [], [], []
    for i, phrase in enumerate(array(data["phrases"],128,"phrases")):
        obj(phrase, {"name","events"}, set(),f"phrase {i+1}")
        names.append(label(phrase["name"],"phrase name"))
        for j, entry in enumerate(array(phrase["events"],1024,"phrase events"),1):
            at = f"phrase {i+1} event {j}"
            if not isinstance(entry,list) or not 2 <= len(entry) <= 3:
                raise ValueError(f"{at} needs [note, ticks] or [note, ticks, direction]")
            note, ticks = entry[:2]
            value = None if note == "-" else pitch(note)
            ticks = integer(ticks,1,1024,at+" ticks")
            direction = entry[2] if len(entry)==3 else None
            if len(entry)==3 and (direction not in ("push","pull") or value is None):
                raise ValueError(f"{at} direction must be push or pull on a sounding note")
            events.append(Event(value,ticks,i,direction))
            spellings.append(note)
            if len(events)>1024:
                raise ValueError("a practice score can contain up to 1024 events")
    return Score(title,tempo,tpb,limits,names,events,spellings)
