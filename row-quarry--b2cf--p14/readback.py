"""Independent byte and signal checks for Row Quarry's own exported bundles."""
from array import array
import io
import json
import math
from pathlib import Path
import struct
import sys
import wave

from recipe import load_recipe, search
from score import arrange


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def read_exact(f, n):
    data = f.read(n)
    require(len(data)==n, "truncated MIDI data")
    return data


def var(f):
    value = 0
    for _ in range(4):
        byte = read_exact(f,1)[0]
        value = (value << 7) + (byte & 127)
        if byte < 128:
            return value
    raise ValueError("invalid MIDI delta or length")


def decode_midi(path):
    events = []
    tempos = []
    with path.open("rb") as f:
        tag, length, fmt, tracks, ppq = struct.unpack(">4sIHHH",read_exact(f,14))
        require((tag,length,fmt,tracks)==(b"MThd",6,1,3), "unexpected SMF header")
        for tr in range(tracks):
            tag, length = struct.unpack(">4sI",read_exact(f,8))
            require(tag==b"MTrk", "missing MIDI track")
            stream = io.BytesIO(read_exact(f,length))
            tick = 0
            active = {}
            end = False
            while stream.tell() < length:
                tick += var(stream)
                status = read_exact(stream,1)[0]
                if status == 255:
                    kind = read_exact(stream,1)[0]
                    data = read_exact(stream,var(stream))
                    if kind == 0x51:
                        require(tr==0 and tick==0 and len(data)==3, "unexpected tempo event")
                        tempos.append(int.from_bytes(data,"big"))
                    if kind == 0x2f:
                        require(not data and stream.tell()==length, "misplaced end of track")
                        end = True
                elif 192 <= status < 208:
                    read_exact(stream,1)
                elif 176 <= status < 192:
                    read_exact(stream,2)
                elif 128 <= status < 160:
                    key, velocity = read_exact(stream,2)
                    channel = status & 15
                    require(channel==tr-1 and tr in (1,2), "note on wrong voice/track")
                    if status >= 144 and velocity > 0:
                        require(key not in active, "overlapping same MIDI key")
                        active[key] = tick, velocity
                    else:
                        require(key in active, "unpaired MIDI note off")
                        start, attack = active.pop(key)
                        events.append((tr-1,start,tick-start,key,attack))
                else:
                    raise ValueError("unexpected MIDI status in this export")
            require(not active and end,"unfinished MIDI track")
        require(not f.read(1),"trailing MIDI bytes")
    require(len(tempos)==1,"expected one constant MIDI tempo")
    return ppq, tempos[0], sorted(events)


def measure_signal(samples, start, stop, channel, rate):
    # The recording's two fixed pans are .75/.25 and .25/.75.
    # Removing the other part leaves a waveform with one rising crossing per period.
    crossings = []
    peak = 0
    previous = None
    for i in range(start, stop):
        left, right = samples[2*i], samples[2*i+1]
        value = 3*left-right if channel == 0 else 3*right-left
        peak = max(peak,abs(value))
        if previous is not None and previous <= 0 < value:
            crossings.append(i-1-previous/(value-previous))
        previous = value
    require(len(crossings)>=3 and peak>200,"no measurable signal in note")
    return rate*(len(crossings)-1)/(crossings[-1]-crossings[0])


def verify(folder):
    folder = Path(folder)
    score = json.loads((folder/"score.json").read_text(encoding="utf-8"))
    spec = load_recipe(folder/"recipe.json")
    saved_search = json.loads((folder/"search.json").read_text(encoding="utf-8"))
    replay = search(spec)
    require(saved_search == replay, "search.json disagrees with a replay of the recipe search")
    candidate = score["candidate"]
    require(type(candidate) is int and 1 <= candidate <= len(replay["candidates"]),
            "candidate number is outside the recipe search results")
    row = replay["candidates"][candidate-1]["row"]
    require(score["row"] == row, "score row disagrees with the numbered search candidate")
    replay_score = arrange(spec, row)
    replay_score["candidate"] = candidate
    require(score == replay_score, "score disagrees with recipe arrangement (sections, rhythm, entry or notes)")
    require(sorted(row)==list(range(12)), "row repeats or omits a pitch")
    deltas = [(row[i+1]-row[i])%12 for i in range(11)]
    require(sorted(deltas)==list(range(1,12)), "row omits a directed interval")
    for actual, locks in ((row,spec["notes"]), (deltas,spec["intervals"])):
        require(len(actual)==len(locks) and all(y is None or x==y for x,y in zip(actual,locks)),
                "row contradicts recipe locks")
    ppq, tempo, midi = decode_midi(folder/"duet.mid")
    require(ppq==score["ppq"] and tempo==score["tempo_us"]==round(60000000/spec["bpm"]), "tempo or PPQ mismatch")
    expected = []
    seen = set()
    for n in score["notes"]:
        ch = ("upper","lower").index(n["part"])
        sec, order = n["section"], n["order"]
        require(1 <= sec <= len(spec["sections"]) and 1 <= order <= 12, "bad source coordinates")
        seen.add((sec,ch,order))
        label = spec["sections"][sec-1][n["part"]]
        require(n["form"]==label, "trace form mismatch")
        name = label.rstrip("0123456789")
        anchor = int(label[len(name):])
        pos = 13-order if name.startswith("R") else order
        interval = row[pos-1]-row[0]
        pc = (anchor + (-interval if "I" in name else interval))%12
        require((n["source_position"],n["pc"],n["midi"]%12)==(pos,pc,pc),"form or source mismatch")
        expected.append((ch,n["tick"],n["duration"],n["midi"],n["velocity"]))
    require(len(seen)==len(expected)==24*len(spec["sections"]),"missing or duplicated phrase notes")
    require(sorted(expected)==midi,"MIDI pitches, dynamics or note times disagree with score")
    with wave.open(str(folder/"duet.wav"),"rb") as w:
        rate, frames = w.getframerate(), w.getnframes()
        require(w.getnchannels()==2 and w.getsampwidth()==2 and rate==score["sample_rate"],"unexpected WAV format")
        data = array("h")
        data.frombytes(w.readframes(frames))
        if sys.byteorder != "little":
            data.byteswap()
        require(len(data)==2*frames,"short WAV")
    def frame(tick):
        return round(tick*rate*tempo/(ppq*1000000))
    require(frames==frame(max(t+d for ch,t,d,key,v in midi))+rate//4,"WAV duration mismatch")
    worst = 0
    measured = []
    for channel, tick, duration, key, velocity in midi:
        a,b = frame(tick),frame(tick+duration)
        margin = (b-a)//10
        frequency = measure_signal(data,a+margin,b-margin,channel,rate)
        heard = 69+12*math.log2(frequency/440)
        err = abs(100*(heard-key))
        require(err < 10, f"WAV pitch mismatch at channel {channel+1}, tick {tick}: {heard:.3f} vs {key}")
        worst = max(worst,err)
        measured.append(round(heard)%12)
    peak = max(map(abs,data))
    require(0 < peak < 32767, "silent or full-scale recording")
    return dict(candidate=candidate, search_candidates=len(replay["candidates"]),
                verified_sections=len(replay_score["sections"]),
                midi_notes=len(midi),pcm_notes=len(measured),seconds=round(frames/rate,3),
                frames=frames,peak=peak,worst_cents=round(worst,4),
                recovered_pcs={"upper":measured[:len(midi)//2], "lower":measured[len(midi)//2:]})
