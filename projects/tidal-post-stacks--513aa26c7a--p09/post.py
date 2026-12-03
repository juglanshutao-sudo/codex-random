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
            elif args.cmd == "show":
                print(voyage.status())
            else:
                edition = print_pack(voyage.deal,Path(args.destination))
                print("已印制开局牌和收件日志",voyage.deal.code,edition)
    except (OSError,ValueError,Budget) as exc:
        parser.exit(2,f"未执行：{exc}\n")


if __name__=="__main__":
    main()
