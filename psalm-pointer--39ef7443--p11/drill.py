"""Create a half-verse call and response exercise with sample-accurate note cues."""
from array import array
import csv
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory

from editions import MIDI, RATE, note_length, note_samples, wave_bytes
from underlay import require


def render(rows, half, count, transpose, speed, echo):
    require(1<=count<=6, "repeats: use 1–6")
    require(-12<=transpose<=12,"transpose: use −12 to +12 semitones")
    require(50<=speed<=150,"speed: use 50–150 percent")
    phrase = array("h")
    notes = []
    for row in rows[half]:
        for p in row["notes"]:
            midi = MIDI[p]+transpose
            start = len(phrase)
            phrase.extend(note_samples(midi,note_length(row["role"],speed)))
            notes.append((start,len(phrase),row,p,midi))
        phrase.extend([0]*round(.035*RATE*100/speed))
    samples = array("h")
    timeline = StringIO()
    writer = csv.writer(timeline,delimiter="\t",lineterminator="\n")
    writer.writerow(("cycle","event","half","syllable","word","text","role","gabc","midi","start_frame","end_frame","start_s","end_s"))

    def cue(cycle,event,start,end,row=None,p="",midi=""):
        word = (row["i"],row["word"],row["text"],row["role"]) if row else ("","","","")
        writer.writerow((cycle,event,half,*word,p,midi,start,end,f"{start/RATE:.5f}",f"{end/RATE:.5f}"))

    def silence(cycle,event,frames):
        start = len(samples)
        samples.extend(array("h",[0])*frames)
        cue(cycle,event,start,len(samples))

    for cycle in range(1,count+1):
        offset = len(samples)
        samples.extend(phrase)
        for start,end,row,p,midi in notes:
            cue(cycle,"note",offset+start,offset+end,row,p,midi)
        if echo:
            silence(cycle,"breath",round(.5*RATE))
            silence(cycle,"sing_alone",len(phrase))
        if cycle < count:
            silence(cycle,"reset",round(.75*RATE))
    return wave_bytes(samples), timeline.getvalue()


def publish_drill(args, rows):
    wav, cues = render(rows,args.half,args.repeat,args.transpose,args.speed,args.echo)
    target = Path(args.out)
    require(not target.exists(),f"{target} already exists; choose a fresh output directory")
    target.parent.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=target.parent) as temp:
        build = Path(temp)/"drill"
        build.mkdir()
        (build/"drill.wav").write_bytes(wav)
        (build/"cues.tsv").write_text(cues,encoding="utf-8")
        build.rename(target)
    print(f"{target}: {args.half}, {args.repeat} cycle(s), {args.speed}% speed, {args.transpose:+} semitones.")
