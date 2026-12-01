"""Command-line play and replay for Seed Court."""
import argparse
import json
import os
import sys
import tempfile
from pathlib import Path

from kalah import Position, analyses, sow


NAMES = ("南", "北")
FORMAT = "seed-court/kalah-six-v1"


def draw(pos):
    b = pos.board
    print("          北坑     6   5   4   3   2   1")
    print("                " + " ".join(f"{n:3}" for n in reversed(b[7:13])))
    print(f"北仓 {b[13]:2}                                      南仓 {b[6]:2}")
    print("                " + " ".join(f"{n:3}" for n in b[:6]))
    print("          南坑     1   2   3   4   5   6")


def describe(seat, pit, step):
    side = NAMES[seat]
    landing = NAMES[step.last // 7] + ("仓" if step.last % 7 == 6 else f"{step.last%7+1}坑")
    result = f"{side}{pit} 播 {step.hand} 粒，末粒落{landing}"
    if step.captured:
        result += f"，夺入 {step.captured} 粒"
    if step.bonus:
        result += f"，{side}方连走"
    if step.position.done:
        result += f"，清盘南 +{step.sweep[0]}、北 +{step.sweep[1]}"
    return result


def verdict(pos):
    s, n = pos.board[6], pos.board[13]
    return f"终局　南 {s} ∶ {n} 北　" + ("平局" if s == n else NAMES[int(n > s)] + "方胜")


def explain(pos, depth):
    lines, nodes = analyses(pos, depth)
    print(f"搜索 {depth} 手，访问 {nodes} 个节点。分值为当前方预计领先的种数。")
    for line in lines:
        trace, state = [], pos
        for pit in line.variation:
            trace.append(NAMES[state.seat] + str(pit))
            state = sow(state, pit).position
        print(f"  {line.pit} 坑  {line.score/8:+7.3f}   {' → '.join(trace)}")
    return lines[0].pit


def save(path, seeds, moves):
    if path is None:
        return
    obj = {"format": FORMAT, "seeds": seeds, "moves": moves}
    path = Path(path)
    fd, tmp = tempfile.mkstemp(prefix=".court-", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf8") as output:
            json.dump(obj, output, indent=2)
            output.write("\n")
        os.replace(tmp, path)
    finally:
        Path(tmp).unlink(missing_ok=True)


def read_match(path):
    obj = json.loads(Path(path).read_text("utf8"))
    if not isinstance(obj, dict) or obj.get("format") != FORMAT:
        raise ValueError("无法识别棋谱的规则版本")
    seeds = obj.get("seeds")
    start = pos = Position.opening(seeds)
    moves = obj.get("moves")
    if not isinstance(moves, list):
        raise ValueError("棋谱缺少走子列表")
    steps = []
    for n, pit in enumerate(moves, 1):
        try:
            step = sow(pos, pit)
        except ValueError as err:
            raise ValueError(f"棋谱第 {n} 手无效：{err}") from err
        steps.append(step)
        pos = step.position
    return seeds, start, moves, steps


def play(args):
    if args.resume:
        seeds, start, moves, steps = read_match(args.resume)
        pos = steps[-1].position if steps else start
    else:
        seeds, moves = args.seeds, []
        pos = Position.opening(seeds)
    path = args.out or args.resume
    if pos.done and args.out:
        save(path, seeds, moves)
    while not pos.done:
        humans = {"south": (0,), "north": (1,), "both": (0,1), "none": ()}[args.human]
        draw(pos)
        if pos.seat in humans:
            options = "/".join(map(str, pos.legal()))
            try:
                choice = input(f"{NAMES[pos.seat]}方 [{options}]　? 提示　q 离开 › ").strip()
            except EOFError:
                choice = "q"
            if choice == "?":
                explain(pos, args.depth)
                continue
            if choice == "q":
                save(path, seeds, moves)
                print("棋谱已保存。" if path else "本次对局结束。")
                return
            try:
                pit = int(choice)
                step = sow(pos, pit)
            except ValueError:
                print("请选择列出的非空坑。")
                continue
        else:
            lines, _ = analyses(pos, args.depth)
            pit = lines[0].pit
            step = sow(pos, pit)
        print(describe(pos.seat, pit, step))
        moves.append(pit)
        save(path, seeds, moves)
        pos = step.position
    draw(pos)
    print(verdict(pos))


def replay(args):
    _, pos, moves, steps = read_match(args.file)
    limit = len(moves) if args.at is None else args.at
    if not 0 <= limit <= len(moves):
        raise ValueError(f"此棋谱可选 0 到 {len(moves)} 手")
    for i in range(limit):
        print(f"{i+1:3}. {describe(pos.seat, moves[i], steps[i])}")
        pos = steps[i].position
    draw(pos)
    if pos.done:
        print(verdict(pos))
    else:
        print(f"第 {limit} 手后，轮到{NAMES[pos.seat]}方。")
        if args.why:
            explain(pos, args.depth)


def main():
    ap = argparse.ArgumentParser(description="种盘法庭 · 六坑 Kalah 对局室")
    sub = ap.add_subparsers(dest="mode", required=True)
    game = sub.add_parser("play", help="挑战电脑、本地双人或电脑演示")
    game.add_argument("--seeds", type=int, choices=range(1,7), default=4)
    game.add_argument("--human", choices=["south","north","both","none"], default="south")
    game.add_argument("--resume", metavar="棋谱")
    game.add_argument("--out", metavar="存档")
    review = sub.add_parser("replay", help="重放棋谱，可停在任意手看变化")
    review.add_argument("file")
    review.add_argument("--at", type=int, metavar="手数")
    review.add_argument("--why", action="store_true")
    for cmd in (game, review):
        cmd.add_argument("--depth", type=int, choices=range(1,9), default=4)
    args = ap.parse_args()
    try:
        (play if args.mode == "play" else replay)(args)
    except (ValueError, OSError) as err:
        ap.exit(2, f"无法进行：{err}\n")


if __name__ == "__main__":
    main()
