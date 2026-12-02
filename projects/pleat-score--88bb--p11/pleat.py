"""Pleat Score — constrained melodeon tablature and rehearsal cards."""
import argparse
from itertools import groupby
import json
import os
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile

from engine import NoRoute, solve
from score import read_layout, read_score
from midi_file import midi

HERE = Path(__file__).resolve().parent
HINTS = {
    "pitch": "check the octave or change the keyboard layout",
    "direction": "remove the direction lock or check the row tuning",
    "air": "adjust starting air/capacity or shorten the held note",
    "reach": "increase max_reach or edit the melodic leap",
    "reversals": "raise the reversal allowance or change an earlier fingering",
}


def result(score, layout):
    try:
        plan = solve(layout.buttons,score.events,score.limits)
    except NoRoute as error:
        i = error.index - 1
        event = score.events[i]
        witness = error.witness
        if witness:
            witness["row"] = layout.rows[witness.pop("row_index")]
        return {
            "playable":False, "title":score.title, "layout":layout.name,
            "event":i+1, "phrase":event.phrase+1,"phrase_name":score.phrases[event.phrase],
            "phrase_event":sum(e.phrase==event.phrase for e in score.events[:i+1]),
            "tick":sum(e.ticks for e in score.events[:i]), "note":score.spellings[i],
            "air_before_range":error.air_range, "rejections":error.rejections,
            "hints":[HINTS[key] for key in error.rejections], "candidate":witness,
        }
    timeline = []
    tick = 0
    for i, (e,step) in enumerate(zip(score.events,plan.steps)):
        button = step.button
        timeline.append({
            "event":i+1, "phrase":e.phrase+1, "phrase_name":score.phrases[e.phrase],
            "tick":tick, "ticks":e.ticks, "note":score.spellings[i], "pitch":e.pitch,
            "direction":step.direction,"row":layout.rows[button.row] if button else None,
            "button":button.number if button else None, "air":step.air,
        })
        tick += e.ticks
    return {"playable":True, "title":score.title, "layout":layout.name, "tempo":score.tempo,
            "ticks_per_beat":score.ticks_per_beat,"capacity":score.limits.capacity,
            "start_air":score.limits.start,"turns":plan.turns,"travel":plan.travel,
            "total_ticks":tick,"events":timeline}


def select_phrase(report, number, layout):
    """Slice the full-score solution; preserve its incoming air and original event IDs."""
    all_events = report["events"]
    phrase = [e.copy() for e in all_events if e["phrase"] == number]
    first = phrase[0]
    source_tick = first["tick"]
    before = report["start_air"] if first["event"] == 1 else all_events[first["event"]-2]["air"]
    old = None
    turns = travel = 0
    for e in phrase:
        e["tick"] -= source_tick
        if e["pitch"] is None:
            continue
        if old:
            turns += old["direction"] != e["direction"]
            travel += (abs(e["button"]-old["button"]) +
                       abs(layout.rows.index(e["row"])-layout.rows.index(old["row"])))
        old = e
    return {**report, "title":report["title"] + " / " + first["phrase_name"],
            "events":phrase, "start_air":before, "source_tick":source_tick,
            "total_ticks":sum(e["ticks"] for e in phrase), "turns":turns, "travel":travel}


def render_text(report):
    lines = [report["title"], report["layout"]]
    if not report["playable"]:
        lines.extend([
            f"STOP at event {report['event']} / phrase {report['phrase']} {report['phrase_name']},"
            f" event {report['phrase_event']} ({report['note']}), tick {report['tick']}.",
            f"Reachable air before note: {report['air_before_range'][0]}..{report['air_before_range'][1]}",
            "Rejected choices: " + ", ".join(f"{k}={v}" for k,v in report["rejections"].items()),
            *[f"  * {hint}" for hint in report["hints"]],
        ])
        candidate = report["candidate"]
        if candidate:
            lines.append(f"One reachable prefix could try {candidate['direction']} "
                         f"{candidate['row']}/{candidate['button']}:")
            for key in candidate["violations"]:
                lines.append({
                    "reversals":f"  reversals needed {candidate['turns_needed']}, allowed {candidate['turns_allowed']}",
                    "reach":f"  reach needed {candidate['reach_needed']}, allowed {candidate['reach_allowed']}",
                    "air":f"  air would move {candidate['air_before']} -> {candidate['air_after']}, allowed 0..{candidate['capacity']}",
                    "direction":f"  required direction {candidate['locked_direction']}, candidate {candidate['direction']}",
                }[key])
        return "\n".join(lines)
    lines.append(f"Quarter = {report['tempo']} BPM | {report['ticks_per_beat']} tick(s)/quarter | "
                 f"{report['turns']} reversals | travel {report['travel']}")
    air = report["start_air"]
    for number, events in groupby(report["events"],key=lambda e:e["phrase"]):
        phrase = list(events)
        lines.extend(["",f"{number}. {phrase[0]['phrase_name']}   [start air {air}/{report['capacity']}]",
                      " tick  pitch  hold   bellows   row/button       end air"])
        for e in phrase:
            loc = f"{e['row']}/{e['button']}" if e["button"] is not None else "—"
            lines.append(f"{e['tick']:5}  {e['note']:<5}  {e['ticks']:>4}   "
                         f"{(e['direction'] or 'rest'):<8}  {loc:<15}  {e['air']:>3}")
            air = e["air"]
    return "\n".join(lines)


def save(path, content):
    with NamedTemporaryFile(dir=path.parent,delete=False) as file:
        tmp = Path(file.name)
        try:
            file.write(content)
            file.close()
            os.replace(tmp,path)
        finally:
            tmp.unlink(missing_ok=True)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("score",type=Path,help="exercise JSON")
    p.add_argument("--layout",type=Path,default=HERE/"examples"/"dg.json",help="keyboard JSON, defaults to the bundled D/G")
    p.add_argument("--format",choices=("text","json","midi"),default="text")
    p.add_argument("--phrase",type=int,help="export one phrase of the solved score, numbered from 1")
    p.add_argument("--tempo",type=int,help="practice quarter notes per minute, 20..300")
    p.add_argument("-o","--output",type=Path,help="output file, defaults to stdout")
    args = p.parse_args(argv)
    try:
        if args.output and args.output.resolve() in {args.score.resolve(),args.layout.resolve()}:
            raise ValueError("output would replace an input file")
        layout = read_layout(args.layout)
        score = read_score(args.score)
        if args.phrase is not None and not 1 <= args.phrase <= len(score.phrases):
            raise ValueError(f"phrase must be in 1..{len(score.phrases)}")
        if args.tempo is not None:
            if not 20 <= args.tempo <= 300:
                raise ValueError("tempo must be in 20..300 BPM")
            score.tempo = args.tempo
        if args.format == "midi" and not args.output:
            raise ValueError("MIDI export needs an output path (-o exercise.mid)")
        report = result(score,layout)
        if report["playable"] and args.phrase is not None:
            report = select_phrase(report,args.phrase,layout)
        if args.format == "midi":
            if not report["playable"]:
                print(render_text(report),file=sys.stderr)
                return 1
            save(args.output,midi(report))
            return 0
        body = json.dumps(report,ensure_ascii=False,indent=2) if args.format=="json" else render_text(report)
        if args.output:
            save(args.output,(body+"\n").encode("utf-8"))
        else:
            print(body)
        return 0 if report["playable"] else 1
    except (ValueError,OSError) as error:
        print(f"pleat: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
