"""Playable terminal edition and portable move-by-move survey records."""
import argparse
import json
import os
import tempfile
from dataclasses import asdict
from pathlib import Path

from game import NAMES, ROCK, WELLS, State, Survey, legal, play, price, recommend, scores

FORMAT = "seam-archive/1"
GUIDE = """On your turn, lay B adds the next strip to wells B and C.
flip B plays that strip in reverse. core B takes the entire B column.
A core earns 1 plus the value of each matching contact, read from bottom up.
Use up to two regular drills, then claim one free core each after all eight strips.
Commands: lay A | flip B | core C | hint | save filename.json | quit"""

def record(survey, moves):
    return {"format": FORMAT, "survey": asdict(survey), "moves": moves}

def save(survey, moves, path):
    path = Path(path)
    contents = json.dumps(record(survey, moves), indent=2) + "\n"
    with tempfile.NamedTemporaryFile("w", dir=path.parent, delete=False) as f:
        name = f.name
        try:
            f.write(contents)
            f.flush()
            os.fsync(f.fileno())
        except BaseException:
            Path(name).unlink(missing_ok=True)
            raise
    try:
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)

def load(path):
    data = json.loads(Path(path).read_text())
    if not isinstance(data, dict) or data.get("format") != FORMAT:
        raise ValueError("unknown survey record format")
    setup = data.get("survey")
    if not isinstance(setup, dict):
        raise ValueError("survey object required")
    seed, bases, cards, cycle = (setup.get(k) for k in ("seed","bases","cards","cycle"))
    if (type(seed) is not int or not isinstance(bases, str) or len(bases) != 5
        or any(c not in ROCK for c in bases) or not isinstance(cycle, str)
        or sorted(cycle) != sorted(ROCK) or not isinstance(cards, list) or len(cards) != 8
        or any(not isinstance(c, str) or len(c) != 2 or c[0] == c[1]
               or any(x not in ROCK for x in c) for c in cards)):
        raise ValueError("invalid setup: five bases, eight two-material strips and a three-material cycle required")
    moves = data.get("moves")
    if not isinstance(moves, list) or len(moves) > 14:
        raise ValueError("invalid move list (maximum 14 turns)")
    survey = Survey(seed, bases, tuple(cards), cycle)
    state = State.start(survey)
    for i, move in enumerate(moves, 1):
        try:
            state = play(survey, state, move)
        except ValueError as e:
            raise ValueError(f"turn {i}: {e}") from e
    return survey, moves, state

def view(survey, state):
    lines = [f"FIELD {survey.seed}     " + ("FINAL ARCHIVE" if state.closing==2 else
             f"{NAMES[state.player].upper()} TO ACT    |    " + ("LAST CORE" if state.used==8 else "SEDIMENTATION"))]
    for i, name in enumerate(NAMES):
        rates = "  ".join(f"{key} +{v}" for key,v in survey.tariffs(i).items())
        lines.append(f"{name:5}  {rates}   |   {state.permits[i]} drills   {scores(survey,state)[i]} pts")
    lines.extend(("", "    A   B   C   D   E"))
    for h in reversed(range(max(map(len, state.wells), default=0))):
        lines.append(f"{h+1:>2}  " + "   ".join(w[h] if len(w)>h else "·" for w in state.wells))
    lines.append("    " + "─"*17 + "  oldest")
    lines.append("Next strips → " + (" ".join(survey.cards[state.used:]) or "exhausted"))
    for p, entries in enumerate(state.archive):
        labels = [f"{well}/{core}={price(core,survey.tariffs(p))}" for well,core in entries]
        lines.append(f"{NAMES[p]} archive  " + ("  ".join(labels) or "—"))
    if state.closing == 2:
        a,b = scores(survey,state)
        lines.append(f"Result    {'Draw' if a==b else NAMES[int(b>a)]+' wins'} ({a}–{b})")
    return "\n".join(lines)

def canonical(text):
    pieces = text.strip().split()
    if len(pieces) == 2:
        return pieces[0].lower() + " " + pieces[1].upper()
    return text.strip().lower()

def live(survey, moves, state, bot, autosave):
    print(GUIDE)
    while True:
        print("\n" + view(survey,state))
        if state.closing == 2:
            return
        if bot and state.player==1:
            move = recommend(survey,state)
            print("Blue plays",move)
        else:
            try:
                raw = input(f"{NAMES[state.player]}> ").strip()
            except EOFError:
                return
            if raw.lower() in ("quit","q"):
                return
            if raw.lower()=="help":
                print(GUIDE)
                continue
            if raw.lower()=="hint":
                print("Suggested move:",recommend(survey,state))
                continue
            if raw.lower().startswith("save "):
                try:
                    save(survey,moves,raw[5:].strip())
                    print("Saved",raw[5:].strip())
                except OSError as e:
                    print("Save failed:",e)
                continue
            move = canonical(raw)
        try:
            state = play(survey,state,move)
        except ValueError as e:
            print(e)
            continue
        moves.append(move)
        if autosave:
            save(survey,moves,autosave)

def main():
    parser = argparse.ArgumentParser(description="Seam Archive • pencil-and-paper geological duel")
    modes = parser.add_subparsers(dest="mode", required=True)
    p = modes.add_parser("play")
    p.add_argument("--seed", type=int, default=17)
    p.add_argument("--resume")
    p.add_argument("--solo", action="store_true", help="play Amber against the Blue surveyor")
    p.add_argument("--save", help="write this record after every successful turn")
    p = modes.add_parser("demo")
    p.add_argument("--seed",type=int,default=17)
    p.add_argument("--save")
    p = modes.add_parser("replay")
    p.add_argument("record")
    p.add_argument("--turn", type=int)
    p = modes.add_parser("ledger", help="itemize each collected contact by its original strip rows")
    p.add_argument("record")
    p.add_argument("--turn", type=int)
    p = modes.add_parser("sheet")
    p.add_argument("output")
    p.add_argument("--filled", action="store_true", help="annotate the sheet using the supplied replay")
    p.add_argument("--turn",type=int, help="stop a filled sheet after this turn")
    choice = p.add_mutually_exclusive_group()
    choice.add_argument("--seed",type=int,default=17)
    choice.add_argument("--record",help="print starting board from an existing record")
    args = parser.parse_args()
    if args.mode=="play":
        if args.resume:
            survey,moves,state=load(args.resume)
        else:
            survey=Survey.deal(args.seed)
            moves,state=[],State.start(survey)
        live(survey,moves,state,args.solo,args.save)
    elif args.mode=="sheet":
        from sheet import render
        if (args.filled and not args.record) or (args.turn is not None and not args.filled):
            raise ValueError("--filled requires --record; --turn requires --filled")
        if args.record:
            survey,moves,_=load(args.record)
        else:
            survey,moves=Survey.deal(args.seed),[]
        if args.turn is not None and not 0<=args.turn<=len(moves):
            raise ValueError("turn outside record")
        Path(args.output).write_text(render(survey,moves[:args.turn] if args.filled else None))
        print("A4 printable board:",args.output)
    else:
        if args.mode=="demo":
            survey=Survey.deal(args.seed)
            moves=[]
            state=State.start(survey)
            while state.closing < 2:
                move=recommend(survey,state)
                moves.append(move)
                state=play(survey,state,move)
            if args.save:
                save(survey,moves,args.save)
        else:
            survey,moves,_=load(args.record)
        state=State.start(survey)
        turn=getattr(args,"turn",None)
        if turn is not None and not 0<=turn<=len(moves):
            raise ValueError("turn outside record")
        if args.mode=="ledger":
            from pencil import ledger
            print(ledger(survey,moves[:turn]))
            return
        for i,move in enumerate(moves[:turn],1):
            print(f"{i:2}. {NAMES[state.player]:5} {move}")
            state=play(survey,state,move)
        print(view(survey,state))

if __name__=="__main__":
    try:
        main()
    except (ValueError,OSError) as exc:
        raise SystemExit(f"Seam Archive: {exc}")
