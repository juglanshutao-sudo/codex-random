"""Play, examine and replay Kayles matches. Python 3.10+, standard library."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import random
import sys
import tempfile

from drills import drill
from verify import verify
from engine import apply, board, grundy, moves, strips, value


def proof(state):
    components = [{"start": start, "length": n, "g": grundy(n)} for start, n in strips(state)]
    options = [{"start": start, "count": count, "next_xor": after}
               for start, count, after in moves(state)]
    return {"board": state, "components": components, "xor": value(state), "options": options}


def explain(state):
    parts = strips(state)
    calculation = " ⊕ ".join(f"G({n})={grundy(n)}" for _, n in parts)
    total = value(state)
    print(f"{calculation or '空盘'}  →  {total}")
    candidates = [(s, c) for s, c, v in moves(state) if v == 0]
    if candidates:
        s, c = candidates[0]
        print(f"有 {len(candidates)} 手可交出零局面；试 {s} {c}  →  {apply(state,s,c)}")
    elif parts:
        s, c, _ = next(iter(moves(state)))
        print(f"每一手都给对手留下制胜回应。例如 {s} {c} → {apply(state, s, c)}。")
    else:
        print("终局，轮到的一方已无合法行动。")


def put_json(path, data):
    path = Path(path)
    staged = None
    try:
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False) as tmp:
            staged = tmp.name
            json.dump(data, tmp, ensure_ascii=False, indent=2)
            tmp.write("\n")
        os.replace(staged, path)
    finally:
        if staged:
            Path(staged).unlink(missing_ok=True)


def validate(record):
    if not isinstance(record, dict) or record.get("format") != "pinbreak/1":
        raise ValueError("无法识别的棋谱版本")
    state = board(record.get("board"))
    if record.get("opponent") not in ("local", "master", "rookie"):
        raise ValueError("无效的对手类型")
    if record.get("seat") not in ("first", "second") or type(record.get("seed")) is not int:
        raise ValueError("无效的座次或种子")
    turns = record.get("moves")
    if not isinstance(turns, list) or len(turns) > len(state):
        raise ValueError("无效的步数")
    for i, pair in enumerate(turns, 1):
        if not isinstance(pair, list) or len(pair) != 2:
            raise ValueError(f"第 {i} 手格式错误")
        try:
            state = apply(state, *pair)
        except ValueError as exc:
            raise ValueError(f"第 {i} 手错误：{exc}") from exc
    return state


def read_match(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    validate(data)
    return data


def response(state, style, seed, ply):
    options = list(moves(state))
    choices = [move for move in options if move[2] == 0] if style == "master" else []
    entropy = hashlib.sha256(f"{seed}/{ply}/{state}".encode()).digest()
    return random.Random(entropy).choice(choices or options)[:2]


def player(ply):
    return "先手" if ply % 2 == 0 else "后手"


def play(record, out):
    state = validate(record)
    turns = record["moves"]
    print("断钉棋  |  拿最后一钉获胜。输入「起点 数量」（位置从 1 起），hint 提示，quit 保存离席。")
    while 'X' in state:
        ply = len(turns)
        print(f"\n{player(ply)}   {state}")
        print("竖立区间  " + "  ".join(f"{s}–{s+n-1}" for s,n in strips(state)))
        human = record["opponent"] == "local" or (ply % 2 == (record["seat"] == "second"))
        if human:
            try:
                line = input("> ").strip()
            except EOFError:
                line = "quit"
            if line == "quit":
                if out:
                    put_json(out, record)
                print("已保存至 " + str(out) if out else "已离席；未指定存档。")
                return
            if line == "hint":
                explain(state)
                continue
            try:
                s,c = map(int, line.split())
                new = apply(state, s, c)
            except ValueError:
                print("请给出合法的「起点 数量」，例如 1 2。")
                continue
        else:
            s,c = response(state, record["opponent"], record["seed"], ply)
            new = apply(state, s, c)
            print(f"电脑取 {s} 起 {c} 钉。")
        turns.append([s,c])
        state = new
        if out:
            put_json(out, record)
    print(f"终盘 {state}  |  {player(len(turns)-1)}获胜。" if turns else "空盘：先手无着，后手获胜。")


def replay(record):
    state = record["board"]
    print("初盘", state)
    for i,(s,c) in enumerate(record["moves"]):
        before = state
        state = apply(state, s, c)
        label = "保持必胜线路" if value(state)==0 else ("错失制胜手" if value(before) else "无制胜手")
        print(f"{i+1:3}  {player(i)} {s:3} × {c}   {state}   {value(before)}→{value(state)}  {label}")
    if "X" in state:
        print(f"未完，轮到{player(len(record['moves']))}。")
    else:
        print(f"终局，{player(len(record['moves'])-1)}获胜。")


def main():
    parser = argparse.ArgumentParser(description="断钉棋 · Kayles 规则与棋谱")
    sub = parser.add_subparsers(dest="command", required=True)
    a = sub.add_parser("play", help="新开一局")
    a.add_argument("--board", default="XXXX.XXX.XXXXX")
    a.add_argument("--opponent", choices=("master","rookie","local"), default="master")
    a.add_argument("--seat", choices=("first","second"), default="first")
    a.add_argument("--seed",type=int,default=0)
    a.add_argument("--save", type=Path)
    a = sub.add_parser("resume", help="继续存档，逐手写回原文件")
    a.add_argument("file",type=Path)
    a = sub.add_parser("replay", help="逐手验证并标出错失的胜着")
    a.add_argument("file",type=Path)
    a = sub.add_parser("solve", help="求解任意棋盘")
    a.add_argument("board")
    a.add_argument("--certificate",type=Path,help="导出分量及所有后继异或值")
    a = sub.add_parser("verify", help="独立校核证书的分量与所有后继")
    a.add_argument("file", type=Path)
    a = sub.add_parser("drill", help="解三道可重放的战术练习")
    a.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()
    try:
        if args.command == "drill":
            drill(args.seed)
        elif args.command == "verify":
            count = verify(json.loads(args.file.read_text(encoding="utf-8")))
            print(f"证书通过：逐项重建 {count} 种合法后继。")
        elif args.command == "solve":
            state = board(args.board)
            explain(state)
            if args.certificate:
                put_json(args.certificate,proof(state))
        elif args.command == "play":
            record = dict(format="pinbreak/1",board=board(args.board),opponent=args.opponent,
                          seat=args.seat,seed=args.seed,moves=[])
            if args.save and "X" not in record["board"]:
                put_json(args.save, record)
            play(record,args.save)
        elif args.command == "resume":
            play(read_match(args.file),args.file)
        else:
            replay(read_match(args.file))
        return 0
    except (ValueError, OSError, RecursionError) as exc:
        print(f"断钉棋：{exc}", file=sys.stderr)
        return 2

if __name__ == "__main__":
    sys.exit(main())
