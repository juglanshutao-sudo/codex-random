"""Measure actual finger changes and extract an independently playable passage."""
from collections import Counter

from model import name

FINGERS = ("Left middle", "Right middle", "Left index", "Right index")
STATES = {"x":"closed","h":"half","o":"open"}


def position(tick, meter):
    bar, offset = divmod(tick, 2*meter)
    return {"bar": bar+1, "beat": offset//2+1, "offbeat": bool(offset % 2)}


def location(pos):
    return f"bar {pos['bar']} / beat {pos['beat']}{'+' if pos['offbeat'] else ''}"


def rank_changes(events, chart, shift, meter):
    changes = []
    previous = None
    for event in events:
        if event.pitch is None:
            previous = None
            continue
        if previous and event.pitch != previous.pitch and not event.held:
            old, new = previous.pitch+shift, event.pitch+shift
            moves = []
            for finger, before, after in zip(FINGERS, chart[old], chart[new]):
                if before != after:
                    moves.append({"finger":finger,"before":STATES[before],"after":STATES[after]})
            if not moves:
                previous = event
                continue
            half = sum("half" in [m["before"],m["after"]] for m in moves)
            changes.append({
                "from":position(previous.start,meter),"to":position(event.start,meter),
                "notes":[name(old),name(new)],"holes":[chart[old],chart[new]],
                "moves":moves,"changed_fingers":len(moves),"half_changes":half,
                "weight":len(moves)+half})
        previous = event
    return sorted(changes,key=lambda row:-row["weight"])


def drill(score, events, chart, shift, bar_filter, repetitions, tempo):
    count = len(score["bars"])
    if bar_filter is not None and not 1 <= bar_filter <= count:
        raise ValueError(f"--bar 须为原谱小节 1–{count}。")
    if not 2 <= repetitions <= 8:
        raise ValueError("--repeat 须在 2–8 之间。")
    if tempo is not None and not 40 <= tempo <= 220:
        raise ValueError("--tempo 须在 40–220 之间。")
    ranked = rank_changes(events,chart,shift,score["beats_per_bar"])
    selected = next((row for row in ranked if bar_filter is None or row["to"]["bar"] == bar_filter),None)
    if selected is None:
        raise ValueError("所选范围没有相邻换指。可选有换指的小节，或用 build 直接导出整曲。")
    first,last = selected["from"]["bar"],selected["to"]["bar"]
    passage = list(score["bars"][first-1:last])
    first_tokens = passage[0].split()
    # A tie entering the clipped passage becomes an attack at each repeat start.
    reset = first_tokens[0].startswith("~")
    if reset:
        first_tokens[0] = first_tokens[0][1:]
        passage[0] = " ".join(first_tokens)
    span = str(first) if first==last else f"{first}-{last}"
    suffix = f" / Bar {span} x{repetitions}"
    output = {**score,"title":score["title"][:70-len(suffix)].rstrip()+suffix,
              "bars":passage*repetitions,"shift":shift,"tempo":tempo or score["tempo"]}
    report = {"original_title":score["title"], "original_bars":count,
              "ranked_count":len(ranked), "distinct_weights":dict(Counter(r["weight"] for r in ranked)),
              "source_bars":[first,last],"repetitions":repetitions,"entry_tie_reattacked":reset,
              "selected":selected,"ranked":ranked}
    return output, report


def focus_card(path, score, report):
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen.canvas import Canvas
    from engrave import INK, MUTED, RULE, RUST, WASH, grip, label, line
    c = Canvas(str(path),pagesize=A4,invariant=1)
    row=report["selected"]
    c.setTitle("Finger change study | "+report["original_title"])
    label(c,38,798,"PENDANT PHRASEBOOK",10,"Vera-Bold",RUST)
    label(c,411,798,"TEACHER  /  STUDY",10,"Vera-Bold")
    line(c,38,785,A4[0]-38,785,INK,1.6)
    label(c,38,732,"Finger change study",40,"Vera-Bold")
    label(c,40,700,report["original_title"],20,"Vera-Italic",max_width=510)
    label(c,40,672,"In the original score",11,"Vera-Bold",MUTED)
    for i, (pos, note, grip_code) in enumerate(zip((row["from"],row["to"]),row["notes"],row["holes"])):
        x=38+i*272
        c.setFillColor(WASH)
        c.rect(x,540,244,112,stroke=0,fill=1)
        label(c,x+14,630,location(pos).upper(),10,"Vera-Bold",RUST)
        label(c,x+14,566,note,36,"Vera-Bold")
        c.saveState()
        c.translate(x+178,585)
        c.scale(2.6,2.6)
        grip(c,0,0,grip_code)
        c.restoreState()
    label(c,38,496,"Fingers to move",23,"Vera-Bold")
    label(c,292,498,f"{row['changed_fingers']} changing   /   {row['half_changes']} half-hole moves",11)
    y=457
    for move in row["moves"]:
        line(c,38,y+17,557,y+17,RULE)
        label(c,43,y,move["finger"],13,"Vera-Bold")
        label(c,295,y,move["before"].upper(),11)
        label(c,397,y,"to",10,"Vera-Italic",MUTED)
        label(c,461,y,move["after"].upper(),11,"Vera-Bold")
        y-=33
    line(c,38,299,557,299,INK)
    label(c,38,268,"Practice passage",23,"Vera-Bold")
    first,last=report["source_bars"]
    passage="bar "+str(first) if first==last else f"bars {first} to {last}"
    label(c,38,236,f"Play original {passage}, {report['repetitions']} times at {score['tempo']} BPM.",14)
    label(c,38,210,"Count one bar of clicks. Start the first card on the next downbeat.",11)
    if report["entry_tie_reattacked"]:
        label(c,38,185,"The clipped tie at the start has a fresh attack on each pass.",11)
    label(c,38,142,"HOW THE PASSAGE WAS CHOSEN",9,"Vera-Bold",RUST)
    label(c,38,119,"Each changing finger counts once. A move into or out of a half-hole adds one.",10)
    label(c,38,101,"Ties and silent gaps create no change to rank. Equal scores keep their original order.",10)
    line(c,38,60,557,60)
    label(c,38,42,"FOUR-HOLE PRACTICE SERIES",8,"Vera-Bold",MUTED)
    label(c,508,42,"01 / 01",9)
    c.showPage()
    c.save()
