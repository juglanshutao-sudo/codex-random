#!/usr/bin/env python3
"""Crease Parliament · open-information paper duel."""
import argparse
from pathlib import Path
import sys

from parliament import Game, actions, awards, count_layers, deal, LESSONS, load, MAX_WIDTH, save, surface

PARTY = {"O":"Circle","X":"Square",".":"blank"}
RULES = """CREASE PARLIAMENT  /  Rules of the sitting

O Circle moves first. X Square moves second. . is an unprinted face.
An opening ticket OX has a Circle front and a Square back, front up.
Every face and every stack is public. Ticket numbers stay with the paper.

L2 lifts the two leftmost columns over the crease. The column nearest
the crease lands on the first fixed column. The far column lands on the next.
Each lifted stack turns upside down. R2 works from the right edge.
Fold at least one column, at most half the current width, rounding down.

Example     A    B   | C    D        L2      -B    -A     (new top)
                                              C     D     (base)
A minus means back up. A and D touch front-to-front, as do B and C.
A second fold can turn a whole stack over. Interior seams stay closed.

When two exposed faces meet, OO gives Circle a vote and XX gives Square
a vote, whoever moved. Blank contact and mixed marks give neither a vote.
Alternate until one stack remains. The higher count wins. Equal counts draw.
For a paper game, mark ticket numbers and fronts/backs before folding.
In play, use hint to see legal folds and their final O-minus-X margins.
"""


def ticket(n):
    return f"#{abs(n)}{'F' if n>0 else 'B'}"


def display(game):
    row=game.row
    width=len(row)
    print(f"\nSITTING {len(game.moves)+1:02}  |  {width} {'columns' if width!=1 else 'column'}  |  O Circle {game.score[0]}    X Square {game.score[1]}")
    print("    "+ " ".join(f"{i:^8}" for i in range(1,width+1)))
    for depth in range(max(map(len,row))):
        cells=[]
        for pile in row:
            if depth>=len(pile):
                cells.append(" "*8)
            else:
                n=pile[depth]
                faces=surface(game.cards,n)+"/"+surface(game.cards,-n)
                cells.append(f"{ticket(n)} {faces}".center(8))
        print("    "+" ".join(cells))
    if width>1:
        print(f"{'O Circle' if game.circle else 'X Square'} to fold   {'  '.join(actions(width))}")


def move(game, action, who):
    party="Circle" if game.circle else "Square"
    contacts=game.play(action)
    print(f"\n{who} · {party} folds {action}")
    for a,b in contacts:
        x,y=surface(game.cards,a),surface(game.cards,b)
        mark=PARTY[x]+" +1" if x==y and x!="." else "no vote"
        print(f"  {ticket(a)} [{x}] meets {ticket(b)} [{y}]  ->  {mark}")


def verdict(game):
    c,s=count_layers(game.cards,game.row)
    if (c,s)!=game.score:
        raise RuntimeError("corrupt sitting: layer tally disagrees with roll call")
    print(f"Independent layer recount    O {c}  /  X {s}   ({len(game.cards)-1} sealed seams)")
    print(f"{'Circle wins' if c>s else 'Square wins' if s>c else 'Draw'}  ·  Circle {c} — {s} Square")


def source(args):
    if args.load:
        return load(args.load)
    if args.lesson:
        title,cards,moves,prompt=LESSONS[args.lesson]
        print(f"\n{title}   /   {prompt}")
        game=Game(cards)
        for action in moves:
            move(game,action,"Setup")
        return game
    if args.width is not None and (args.cards or args.lesson):
        raise ValueError("--width belongs to a seeded deal")
    if args.cards:
        return Game(args.cards)
    seed=args.seed if args.seed is not None else 47
    width=args.width if args.width is not None else 8
    print(f"Public deal   seed {seed}  ·  width {width}")
    return Game(deal(seed,width))


def header(game):
    print("CREASE PARLIAMENT    /    Open roll")
    print("Tickets F/B   "+"   ".join(f"#{i} {pair[0]}/{pair[1]}" for i,pair in enumerate(game.cards,1)))
    print("Stacks read down from top. #3F = ticket 3 front up. Each pair reads up / down.")


def interact(game,args):
    while len(game.row)>1:
        side="circle" if game.circle else "square"
        if args.side in (side,"both"):
            try:
                line=input(f"{side}> ").strip()
            except EOFError:
                print("\nSitting paused.")
                return
            if line.lower() in ("q","quit"):
                print("Sitting paused.")
                return
            if line.lower()=="hint":
                print("Optimal final Circle minus Square: "+"  ".join(f"{m} {v:+}" for m,v in game.options().items()))
                continue
            if line.lower()=="rules":
                print(RULES)
                continue
            if line.lower().startswith("save "):
                path=line[5:].strip()
                try:
                    save(game,path)
                    print(f"Saved {path}")
                except OSError as exc:
                    print(f"Could not save: {exc}")
                continue
            try:
                move(game,line.upper(),"Player")
            except ValueError as exc:
                print(exc)
                continue
        else:
            move(game,game.best(),"Computer")
        display(game)


def make_parser():
    parser=argparse.ArgumentParser(description="Crease Parliament: a perfect-information folding duel")
    sub=parser.add_subparsers(dest="command")
    sub.add_parser("rules",help="read rules and a four-ticket diagram")
    sub.add_parser("lessons",help="list playable lessons")
    replay=sub.add_parser("replay",help="reconstruct every fold and count the final layers")
    replay.add_argument("file",type=Path)
    for name,desc in (("play","play with another person or the exact opponent"),("line","apply a list of folds")):
        p=sub.add_parser(name,help=desc)
        where=p.add_mutually_exclusive_group()
        where.add_argument("--lesson",choices=LESSONS)
        where.add_argument("--load",type=Path,help="continue an existing roll")
        where.add_argument("--seed",type=int,help="public integer seed; default 47")
        where.add_argument("--cards",nargs="+",help="front/back pairs using O X .")
        p.add_argument("--width",type=int,help=f"seeded strip width, 1–{MAX_WIDTH}; default 8")
        p.add_argument("--save",type=Path,help="write a complete or paused sitting")
        if name=="play":
            p.add_argument("--side",choices=("circle","square","both","watch"),default="circle",
                           help="which side(s) are human; watch lets the computer play both")
        else:
            p.add_argument("--moves",nargs="+",default=[],help="folds such as L1 R2")
            p.add_argument("--finish",action="store_true",help="both parties play optimally from the last fold")
    return parser


def main(argv=None):
    args=make_parser().parse_args(argv if argv is not None else sys.argv[1:] or ["play"])
    if args.command=="rules":
        print(RULES)
        return
    if args.command=="lessons":
        for key,(title,_,_,prompt) in LESSONS.items():
            print(f"{key:10} {title}\n           {prompt}")
        return
    if args.command=="replay":
        sitting=load(args.file)
        game=Game(sitting.cards)
        header(game)
        display(game)
        for action in sitting.moves:
            move(game,action,"Record")
            display(game)
        if len(game.row)==1: verdict(game)
        else: print("Open sitting. Resume with play --load FILE.")
        return
    if args.width is not None and (args.lesson or args.load or args.cards):
        raise ValueError("--width belongs to a seeded deal")
    game=source(args)
    header(game)
    if args.command=="play":
        print("Commands   fold (e.g. L1), hint, rules, save PATH, q")
    display(game)
    if args.command=="play":
        interact(game,args)
    elif args.command=="line":
        for action in args.moves:
            move(game,action.upper(),"Line")
            display(game)
        if args.finish:
            while len(game.row)>1:
                move(game,game.best(),"Computer")
                display(game)
    if args.save:
        save(game,args.save)
        print(f"Saved {args.save}")
    if len(game.row)==1:
        verdict(game)


if __name__=="__main__":
    try:
        main()
    except (OSError, ValueError) as exc:
        print(f"Error: {exc}",file=sys.stderr)
        sys.exit(2)
