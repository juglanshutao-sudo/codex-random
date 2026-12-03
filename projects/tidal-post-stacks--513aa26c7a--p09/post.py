#!/usr/bin/env python3
"""Terminal post office. Save the deal plus its replayable move history."""
import argparse
import json
import os
from pathlib import Path
import shlex
import sys
import tempfile

from game import Budget, Deal, NAMES, Solver, actions, advance, branches, generate
from paper import print_pack


def describe(pair):
    mark, weight = pair
    return f"{mark}{NAMES[mark]}·{weight}"


def encode_move(move):
    side, i = move
    return f"{side}{i+1}"


def decode_move(value):
    if (not isinstance(value, str) or len(value) not in (2,3)
        or value[0] not in "LRS" or not value[1:].isascii() or not value[1:].isdigit()
        or value[1] == "0"):
        raise ValueError("动作格式例如 L2、R2、S2")
    return value[0], int(value[1:])-1


class Voyage:
    def __init__(self, deal, log=()):
        self.deal = deal
        self.row, self.orders = deal.cards, deal.orders
        self.piles = [(i,) for i in range(1, len(self.row)+1)]
        self.log = []
        for cmd in log:
            self.move(cmd)

    def move(self, cmd):
        move = side, i = decode_move(cmd)
        if move not in actions(self.row, self.orders):
            raise ValueError("该位置或动作不合法；可输入 moves 查看")
        if side == "S":
            self.piles.pop(i)
        else:
            left, right = self.piles[i:i+2]
            self.piles[i:i+2] = [left+right if side == "L" else right+left]
        self.row, self.orders = advance(self.row, self.orders, move)
        self.log.append(encode_move(move))

    def status(self):
        line = f"航次 {self.deal.code}  |  已封 {3-len(self.orders)}/3  |  步 {len(self.log)}"
        orders = " → ".join(map(describe,self.orders)) or "全部签收"
        piles = [f"  {i}. {describe(pair)}  [顶→底 {'/'.join(f'{c:02d}' for c in stack)}]"
                 for i,(pair,stack) in enumerate(zip(self.row,self.piles),1)]
        outcome = (["全数送达。"] if not self.row and not self.orders else
                   ["停航：无合法步。"] if not list(actions(self.row,self.orders)) else [])
        return "\n".join([line, f"余单  {orders}", *piles, *outcome])

    def save(self, filename):
        obj = {"format":"tidal-post/1", "deal":self.deal.as_dict(), "history":self.log}
        p = Path(filename)
        with tempfile.NamedTemporaryFile(mode="w",encoding="utf8",dir=p.parent,
                                         delete=False) as stream:
            tmp = Path(stream.name)
            try:
                json.dump(obj,stream,ensure_ascii=False,indent=2)
                stream.write("\n")
                stream.flush()
                os.fsync(stream.fileno())
            except BaseException:
                tmp.unlink(missing_ok=True)
                raise
        try:
            tmp.replace(p)
        finally:
            tmp.unlink(missing_ok=True)

    @classmethod
    def load(cls, filename):
        with open(filename,encoding="utf8") as stream:
            obj = json.load(stream)
        if not isinstance(obj,dict) or obj.get("format") != "tidal-post/1":
            raise ValueError("不能识别此存档格式")
        deal = Deal.parse(obj.get("deal"))
        history = obj.get("history")
        if not isinstance(history,list) or len(history)>len(deal.cards):
            raise ValueError("历史记录错误")
        return cls(deal,history)


HELP = """L2 / R2  合并当前位置 2 和 3，保留左 / 右堆在上
S2       用位置 2 签收下一单
moves    列出合法动作      hint     单步提示
undo     撤回一步          save 路径  保存局面（覆盖该路径）
show     查看当前局面      quit     离开（需自行保存）"""


def play(voyage):
    print(HELP, voyage.status(), sep="\n\n")
    while True:
        try:
            words = shlex.split(input("邮栈> "))
            if not words:
                continue
            cmd, *args = words
            if cmd == "save" and len(args)==1:
                voyage.save(args[0])
                print("已保存",args[0])
            elif args:
                print("输入 help 查看格式")
            elif cmd == "quit":
                return
            elif cmd == "help":
                print(HELP)
            elif cmd == "show":
                print(voyage.status())
            elif cmd == "moves":
                print(" ".join(map(encode_move,actions(voyage.row,voyage.orders))) or "无合法动作")
            elif cmd == "hint":
                solver = Solver(200000)
                step = next((m for m,s in branches(voyage.row,voyage.orders) if solver.wins(s)),None)
                print("试走 "+encode_move(step) if step else
                      "已全数送达" if not voyage.row else "此分支无法送达全部邮件，可撤回")
            elif cmd == "undo":
                if voyage.log:
                    voyage = Voyage(voyage.deal,voyage.log[:-1])
                    print(voyage.status())
                else:
                    print("已在起点")
            else:
                voyage.move(cmd.upper())
                print(voyage.status())
        except EOFError:
            return
        except (ValueError, OSError, Budget) as exc:
            print("未执行：",exc)



def paper_moves(args, deal):
    if args.log is None:
        if not args.moves:
            raise ValueError("请给出纸上动作或 --log 记录文件")
        code = args.voyage
        moves = " ".join(args.moves).split()
    else:
        if args.moves or args.voyage is not None:
            raise ValueError("使用 --log 时，由记录文件提供航次与动作")
        lines = args.log.read_text(encoding="utf-8-sig").splitlines()
        header = lines[0].split() if lines else []
        if len(header) != 2 or header[0] != "航次":
            raise ValueError("纸上记录的首行格式为：航次 航次号")
        code = header[1]
        moves = " ".join(lines[1:]).split()
    if code is not None and code.upper() != deal.code:
        raise ValueError(f"航次不符：纸上记录 {code}，存档 {deal.code}")
    return moves


def replay(deal, moves, retry):
    voyage = Voyage(deal)
    solver = Solver(200000)
    can_win = solver.wins((voyage.row, voyage.orders))
    initial_winnable = can_win
    first_loss = None
    print(f"航次 {deal.code}　从起点核对纸上记录")
    for index, raw in enumerate(moves, 1):
        cmd = raw.upper()
        try:
            voyage.move(cmd)
        except ValueError as exc:
            raise ValueError(f"第 {index} 步 {raw!r} 有误；前 {index-1} 步合法。{exc}") from exc
        after = solver.wins((voyage.row, voyage.orders))
        if can_win and not after:
            first_loss = index
        can_win = after
        state = ("全数送达" if not voyage.orders and not voyage.row else
                 "仍有胜线" if after else "已无胜线")
        print(f"{index:2}  {cmd:3}   余 {len(voyage.row):2} 堆   已封 {3-len(voyage.orders)}/3   {state}")
    if voyage.row and not list(actions(voyage.row, voyage.orders)):
        print("记录末尾停航：无合法步。")
    if first_loss is not None:
        print(f"首次失去胜线：第 {first_loss} 步 {voyage.log[first_loss-1]}。")
        resume = Voyage(deal, voyage.log[:first_loss-1])
        print(f"分叉前河道（步 {len(resume.log)}）")
        print(resume.status())
    else:
        resume = voyage
        print("这段记录一直保有胜线。" if initial_winnable else "此开局原已无胜线。")
    if retry is not None:
        resume.save(retry)
        print(f"已保存可复盘位置：第 {len(resume.log)} 步，{retry}")

def main():
    parser = argparse.ArgumentParser(description="潮汐邮栈 · 可打印的河运独游")
    subs = parser.add_subparsers(dest="cmd",required=True)
    new = subs.add_parser("new",help="生成一盘带实质岔路的邮局")
    new.add_argument("file",help="开局存档路径")
    for name, default in (("seed",46),("cards",9),("marks",3),("max-weight",3),
                          ("budget",45000),("attempts",300)):
        new.add_argument("--"+name,type=int,default=default)
    new.add_argument("--tickets",metavar="C4,A4,B8",help="依次指定三单")
    for cmd in ("play","show","print"):
        sub = subs.add_parser(cmd)
        sub.add_argument("file")
        if cmd == "print":
            sub.add_argument("destination",help="输出目录或 .zip 纸样包")
    review = subs.add_parser("replay",help="导入纸上记录，定位首次失去胜线的那一步")
    review.add_argument("file",help="同一航次的存档，始终从开局复盘")
    review.add_argument("moves",nargs="*",help="按顺序给出 L2 R3 S1 等动作")
    review.add_argument("--voyage",help="核对纸样顶部航次号")
    review.add_argument("--log",type=Path,help="文本记录，首行为“航次 航次号”")
    review.add_argument("--retry",type=Path,help="保存首次败线前的位置（其余情况保存记录末尾）")
    args = parser.parse_args()
    try:
        if args.cmd == "new":
            orders = None
            if args.tickets is not None:
                parts = args.tickets.upper().split(",")
                if any(len(x)<2 or not x[1:].isascii() or not x[1:].isdigit() for x in parts):
                    raise ValueError("订单格式例如 C4,A4,B8")
                orders = tuple((x[0],int(x[1:])) for x in parts)
            deal, stats = generate(args.seed,args.cards,args.max_weight,args.marks,
                                   args.budget,args.attempts,orders)
            Voyage(deal).save(args.file)
            print("航次",deal.code, json.dumps(stats))
        else:
            voyage = Voyage.load(args.file)
            if args.cmd == "play":
                play(voyage)
            elif args.cmd == "replay":
                moves = paper_moves(args, voyage.deal)
                replay(voyage.deal, moves, args.retry)
            elif args.cmd == "show":
                print(voyage.status())
            else:
                edition = print_pack(voyage.deal,Path(args.destination))
                print("已印制开局牌和收件日志",voyage.deal.code,edition)
    except (OSError,ValueError,Budget) as exc:
        parser.exit(2,f"未执行：{exc}\n")


if __name__=="__main__":
    main()
