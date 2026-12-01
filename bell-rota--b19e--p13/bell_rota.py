"""Bell Rota rehearsal planner. All input and output use UTF-8."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys

from rota import parse, solve


def read_json(path):
    def pairs(entries):
        obj = {}
        for k,v in entries:
            if k in obj:
                raise ValueError(f"duplicate field {k}")
            obj[k] = v
        return obj
    with open(path, "rb") as f:
        data = f.read(4*1024*1024+1)
    if len(data)>4*1024*1024:
        raise ValueError("file exceeds 4 MiB")
    return json.loads(data.decode("utf-8"),object_pairs_hook=pairs)


def canonical(obj):
    return json.dumps(obj,sort_keys=True,ensure_ascii=False,separators=(",",":"))


def replay(score,rows):
    """Reconstruct the schedule from rows using hand/bell timelines, separate from solver state."""
    if not isinstance(rows,list) or len(rows)!=len(score.notes):
        raise ValueError("chart length differs from score")
    hands = {h.name:h for h in score.hands}
    hand_history, bell_history = {}, {}
    changes = 0
    for row,n in zip(rows,score.notes):
        if not isinstance(row,dict) or not isinstance(row.get("hand"),str) or row["hand"] not in hands:
            raise ValueError(f"unknown hand at attack {n.id}")
        hand = hands[row["hand"]]
        if n.pin and n.pin!=hand.name or hand.bells is not None and n.bell not in hand.bells:
            raise ValueError(f"ineligible hand at attack {n.id}")
        hand_last = hand_history.get(hand.name)
        bell_last = bell_history.get(n.bell)
        if hand_last is None and bell_last is None:
            action, ready = "preload", 0
        elif hand_last is not None and bell_last is hand_last:
            action, ready = "keep", hand_last["release_ms"]
        else:
            action = "pickup"
            ready = hand.change + max(r["release_ms"] for r in (hand_last,bell_last) if r)
            changes += 1
        expect = {"attack":n.id,"bell":n.bell,"at_ms":n.at,"release_ms":n.end,"hand":hand.name,
                  "action":action,"earliest_ms":ready,"from_hand":bell_last["hand"] if bell_last else None}
        if ready>n.at or canonical(expect)!=canonical(row):
            raise ValueError(f"rehearsal conflict or altered row at attack {n.id}")
        hand_history[hand.name] = bell_history[n.bell] = row
    return changes


def check(score, report, digest, budget):
    if not isinstance(report,dict) or report.get("score_sha256")!=digest:
        raise ValueError("report belongs to a different score")
    status = report.get("status")
    if status=="feasible" and replay(score,report.get("rows"))!=report.get("changes"):
        raise ValueError("change count disagrees with chart")
    if status not in ("feasible","impossible"):
        raise ValueError("expected a feasible plan or an impossibility certificate")
    result = solve(score,budget)
    if result["status"]=="undetermined":
        return False
    # Equal-cost schedules can have different fingering. Verify the objective and state counts.
    if status=="feasible" and result["status"]==status:
        result["rows"] = report["rows"]
    result["score_sha256"] = digest
    if canonical(result)!=canonical(report):
        raise ValueError("exact replay disagrees with the report")
    return True


def display(score,result,fmt):
    if fmt=="json":
        print(json.dumps(result,indent=2,ensure_ascii=False))
        return
    status = result["status"]
    if fmt=="csv" and status=="feasible":
        writer = csv.DictWriter(sys.stdout,fieldnames=list(result["rows"][0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(result["rows"])
        return
    stream = sys.stderr if fmt=="csv" else sys.stdout
    print(f"{score.title}  |  {status.upper()}",file=stream)
    if status=="undetermined":
        print(f"Work budget {result['budget']} reached at {result['at_ms']} ms.",file=stream)
    elif status=="impossible":
        c=result["certificate"]
        print(f"First blocked chord at {c['at_ms']} ms after {len(c['prefix_sizes'])} playable chords.",file=stream)
        if c["reason"]=="one_physical_bell":
            print(f"{c['bell']} is still ringing until {c['release_ms']} ms.",file=stream)
        elif c["reason"]=="chord_capacity":
            print(f"{len(c['attacks'])} attacks require {len(c['available_hands'])} available hands to cover them.",file=stream)
        else:
            for g in c["hall_groups"]:
                bells=", ".join(score.notes[i].bell for i in g["attacks"])
                names=", ".join(g["hands"]) or "(none)"
                print(f"{g['states']} prior state(s): [{bells}] must share {len(g['hands'])} possible hand(s) {names}",file=stream)
                for d in g["example_delays"]:
                    if d["later_ready_ms"]:
                        print(f"  {score.notes[d['attack']].bell}, example earliest ms: {d['later_ready_ms']}",file=stream)
    else:
        print(f"{len(result['rows'])} strikes  |  {result['changes']} pickups after preloading\n",file=stream)
        print("ATTACK   RING ms   DAMP ms   HAND             BELL         INSTRUCTION",file=stream)
        for r in result["rows"]:
            action=r["action"]
            if action=="pickup":
                start=r["at_ms"]-next(h.change for h in score.hands if h.name==r["hand"])
                action=f"pick up at {start} ms"
                if r["from_hand"] and r["from_hand"]!=r["hand"]:
                    action+=f" (from {r['from_hand']} via table)"
            print(f"{r['attack']:>6} {r['at_ms']:>9} {r['release_ms']:>9}   {r['hand']:<16} {r['bell']:<12} {action}",file=stream)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    cmds=parser.add_subparsers(dest="command",required=True)
    for cmd in ("plan","verify"):
        sub=cmds.add_parser(cmd)
        sub.add_argument("score",type=Path)
        sub.add_argument("--budget",type=int,default=500000,help="maximum hand checks and search edges (default 500000)")
        if cmd=="verify":
            sub.add_argument("report",type=Path)
        else:
            sub.add_argument("--format",choices=["json","chart","csv"],default="json")
    args=parser.parse_args()
    try:
        data=read_json(args.score)
        score=parse(data)
        digest=hashlib.sha256(canonical(data).encode()).hexdigest()
        if args.command=="verify":
            if not check(score,read_json(args.report),digest,args.budget):
                print("Verification work budget reached.",file=sys.stderr)
                return 3
            print("Verified score, certificate or chart, and exact search outcome.")
            return 0
        report=solve(score,args.budget)
        report["score_sha256"]=digest
        display(score,report,args.format)
        return {"feasible":0,"impossible":1,"undetermined":3}[report["status"]]
    except (ValueError,OSError,RecursionError) as e:
        print(f"Bell Rota: {e}",file=sys.stderr)
        return 2


if __name__=="__main__":
    sys.exit(main())
