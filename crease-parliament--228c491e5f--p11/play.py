#!/usr/bin/env python3
"""Crease Parliament · open-information paper duel."""
import argparse
from pathlib import Path
import sys

from parliament import Game, actions, deal, LESSONS, load, MAX_WIDTH, save, surface, terminal_result

PARTY = {"O":"Circle 圆印","X":"Square 方印",".":"blank 空白"}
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


CHINESE_RULES = """圆印先折，方印后折。O 代表圆印，X 代表方印，点号代表空白。
每张票的正、背两面各有一个印记。F 表示正面朝上，B 表示背面朝上。
L2 从左端折起两列，R2 从右端折起两列；长度最多为当前列数的一半，向下取整。
整堆翻转，底层变成顶层，每片正背互换。接缝封死，两个原先朝上的面相遇。
圆圆给圆印一票，方方给方印一票。其余零票。无论谁折，票都归印记相同的一方。
最后剩一堆时，多数方胜，同票和局。会中可以输入 提示、查看 1、规则、保存 路径、退出。
"""

LESSON_ZH = {
    "contact":"两张票的哪一面会相碰？折一次，替圆印赢下一票。",
    "hinge":"试折 L2。这一手封出两条缝，各给哪一方得票？",
    "minority":"圆印已折 L2。现在轮到方印，只有一手能稳胜。",
    "swing":"圆印先手。有办法稳胜吗？比较 R2 和 R3 的后果。",
}


def ticket(n):
    return f"#{abs(n)}{'F' if n>0 else 'B'}"


def display(game):
    row=game.row
    width=len(row)
    print(f"\nSITTING {len(game.moves)+1:02}  |  {width} {'columns' if width!=1 else 'column'}  |  O Circle {game.score[0]}    X Square {game.score[1]}")
    for start in range(0,width,6):
        panel=row[start:start+6]
        print(f"  columns {start+1}–{start+len(panel)}  ·  顶层向下读 / top first")
        print("  depth  "+" ".join(f"{i:^8}" for i in range(start+1,start+len(panel)+1)))
        for depth in range(max(map(len,panel))):
            cells=[]
            for pile in panel:
                if depth>=len(pile):
                    cells.append(" "*8)
                else:
                    n=pile[depth]
                    faces=surface(game.cards,n)+"/"+surface(game.cards,-n)
                    cells.append(f"{ticket(n)} {faces}".center(8))
            print(f"  {depth+1:>3}    "+" ".join(cells).rstrip())
    if width>1:
        print(f"{'O Circle' if game.circle else 'X Square'} to fold / 待折   {'  '.join(actions(width))}")


def move(game, action, who):
    party="Circle" if game.circle else "Square"
    old=game.row
    contacts=game.play(action)
    k=int(action[1:])
    left=action.startswith("L")
    print(f"\n{who} · {party} folds {action} / {'圆印' if party=='Circle' else '方印'}折")
    for offset,(a,b) in enumerate(contacts):
        moving=k-1-offset if left else len(old)-k+offset
        fixed=k+offset if left else len(old)-k-1-offset
        current=fixed-k if left else fixed
        pile=old[moving]
        before=" ".join(ticket(n) for n in pile)
        after=" ".join(ticket(-n) for n in reversed(pile))
        print(f"  旧列 {moving+1} 翻到旧列 {fixed+1} (现列 {current+1}) · top first / 顶层向下")
        print(f"    {before}  ->  {after}  |  on {ticket(old[fixed][0])}")
        x,y=surface(game.cards,a),surface(game.cards,b)
        mark=PARTY[x]+" +1" if x==y and x!="." else "no vote 无票"
        print(f"  {ticket(a)} [{x}] meets {ticket(b)} [{y}]  ->  {mark}")


def verdict(game,forecast=None):
    c,s=terminal_result(game,forecast)
    print(f"Independent layer recount    O {c}  /  X {s}   ({len(game.cards)-1} sealed seams)")
    print(f"{'Circle wins 圆印胜' if c>s else 'Square wins 方印胜' if s>c else 'Draw 和局'}  ·  Circle {c} — {s} Square")


def coached_replay(record):
    position=Game(record.cards)
    print("\n复盘教练 / Roll-call coach · 以下票差均为终局圆减方")
    for turn,action in enumerate(record.moves,1):
        values=position.options()
        best=(max if position.circle else min)(values.values())
        actual=values[action]
        if actual==best:
            position.play(action)
            continue
        choices=[m for m,v in values.items() if v==best]
        party="Circle 圆印" if position.circle else "Square 方印"
        print(f"First loss / 首次让分 · 第 {turn} 折 · {party} {action} · 最优票差 {best:+} → {actual:+} · 损失 {abs(actual-best)}")
        print("可保持最佳终局的折法 / best folds    "+" ".join(choices))
        print("两条线均从同一局面出发，分岔后双方均下最优手。")
        for name,first in (("实走分支 / played",action),("替代分支 / alternative",choices[0])):
            branch=Game(record.cards)
            for prior in position.moves:
                branch.play(prior)
            branch.play(first)
            while len(branch.row)>1:
                branch.play(branch.best())
            continuation=branch.moves[len(position.moves):]
            print(f"\n{name} · {' '.join(continuation)}")
            print("$ python play.py line --cards "+" ".join(branch.cards)+" --moves "+" ".join(branch.moves))
            print("终堆 / top to bottom    "+" ".join(ticket(n) for n in branch.row[0]))
            verdict(branch,values[first])
        return
    print(f"已走折法均保持最优票差 / No margin lost in {len(record.moves)} recorded folds.")


def source(args):
    if args.load:
        return load(args.load)
    if args.lesson:
        title,cards,moves,prompt=LESSONS[args.lesson]
        print(f"\n{title}   /   {prompt}\n{LESSON_ZH[args.lesson]}")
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
    for start in range(0,len(game.cards),6):
        print("Tickets F/B   "+"   ".join(f"#{i} {pair[0]}/{pair[1]}" for i,pair in enumerate(game.cards[start:start+6],start+1)))
    print("Stacks read down from top. #3F = ticket 3 front up. Each pair reads up / down.")
    print("F 正朝上，B 背朝上；印记按上面 / 下面读。O 圆印，X 方印，. 空白。")


def inspect_pile(game,value):
    if not value.isascii() or not value.isdigit() or len(value)>2 or not 1<=int(value)<=len(game.row):
        print(f"列号范围 1–{len(game.row)} / use a current column number")
        return
    pile=game.row[int(value)-1]
    print(f"现列 {int(value)} · 顶层 → 底层 / top to bottom")
    for layer,n in enumerate(pile,1):
        print(f"  第 {layer} 层  {ticket(n)}   上 {surface(game.cards,n)} / 下 {surface(game.cards,-n)}")
        if layer<len(pile):
            down=surface(game.cards,-n)
            up=surface(game.cards,pile[layer])
            result=PARTY[down]+" +1" if down==up and down!="." else "no vote 无票"
            print(f"       封缝 / seam   {down} × {up}   {result}")


def interact(game,args):
    while len(game.row)>1:
        side="circle" if game.circle else "square"
        if args.side in (side,"both"):
            try:
                line=input(f"{side}> ").strip()
            except EOFError:
                print("\nSitting paused.")
                return
            if line.lower() in ("q","quit","退出"):
                print("Sitting paused.")
                return
            if line.lower() in ("hint","提示"):
                print("终局圆减方 / Optimal final Circle minus Square: "+"  ".join(f"{m} {v:+}" for m,v in game.options().items()))
                continue
            if line.lower() in ("rules","规则"):
                print(CHINESE_RULES+RULES)
                continue
            parts=line.split(maxsplit=1)
            command=parts[0].lower() if parts else ""
            if command in ("pile","查看","堆"):
                inspect_pile(game,parts[1] if len(parts)==2 else "")
                continue
            if command in ("save","保存") and len(parts)==2:
                path=parts[1]
                try:
                    save(game,path)
                    print(f"Saved {path}")
                except OSError as exc:
                    print(f"Could not save: {exc}")
                continue
            try:
                move(game,line.upper(),"Player")
            except ValueError as exc:
                print(f"{exc}。折法无效，请从当前合法动作中选择。")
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
    replay.add_argument("--coach",action="store_true",help="find the first suboptimal fold and replay both optimal continuations")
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
        print(CHINESE_RULES+RULES)
        return
    if args.command=="lessons":
        for key,(title,_,_,prompt) in LESSONS.items():
            print(f"{key:10} {title}\n           {prompt}\n           {LESSON_ZH[key]}")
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
        if args.coach:
            coached_replay(sitting)
        return
    if args.width is not None and (args.lesson or args.load or args.cards):
        raise ValueError("--width belongs to a seeded deal")
    game=source(args)
    header(game)
    if args.command=="play":
        print("输入折法（如 L1）· 提示 hint · 查看 N / pile N · 规则 rules · 保存 PATH / save PATH · 退出 q")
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
