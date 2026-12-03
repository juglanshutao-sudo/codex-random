"""Exact finite top-k secretary policies and relative-rank-only play."""
import argparse
import json
import random
from dataclasses import dataclass
from fractions import Fraction as F
from math import comb
from pathlib import Path


@dataclass
class Policy:
    n: int
    k: int
    rewards: dict
    wait: dict
    cutoff: dict
    optimal: F
    records: list

    @property
    def skips(self):
        best = max(self.records)
        return [s for s, value in enumerate(self.records) if value == best]


def solve(n, k):
    if not 1 <= k <= n <= 100:
        raise ValueError("需要 1 ≤ k ≤ N ≤ 100")
    rewards, wait, cutoff = {}, {}, {}
    value = F(0)
    for t in range(n, 0, -1):
        # Count the t-subsets of absolute ranks with at least r top-k ranks.
        row = {}
        count = 0
        for r in range(t, 0, -1):
            if r <= k and t-r <= n-k:
                count += comb(k, r) * comb(n-k, t-r)
            row[r] = F(count, comb(n, t))
        rewards[t] = row
        wait[t] = value if t < n else None
        cutoff[t] = max((r for r in row if t == n or row[r] >= value), default=0)
        value = sum(max(v, value) for v in row.values()) / t
    # After the observation window, all thresholds follow the same record rule.
    # Unseen relative ranks are independent; skipping s gives its t=s+1 value.
    record_value = F(k, n)
    records = [record_value] * n
    for t in range(n-1, 0, -1):
        record_value = (rewards[t][1] + (t-1)*record_value) / t
        records[t-1] = record_value
    return Policy(n, k, rewards, wait, cutoff, value, records)


def observations(deck):
    seen = []
    for card in deck:
        seen.append(card)
        yield len(seen), 1 + sum(x < card for x in seen)


def report(p):
    base = max(p.records)
    print(f"N={p.n}  目标=前 {p.k} 名    最优={p.optimal}    最佳纪录={base}    差={p.optimal-base}")
    print("最优观察张数 s =", ", ".join(map(str,p.skips)))
    print("时点   可收下的相对名次    放弃后最优胜率")
    for t in range(1, p.n+1):
        c = p.cutoff[t]
        window = "无" if c == 0 else ("1" if c == 1 else f"1…{c}")
        print(f"{t:>3}    {window:<14} {p.wait[t] if t < p.n else '末张强收'}")


def load_deck(path):
    data = json.loads(Path(path).read_text(encoding='utf-8'))
    if not isinstance(data, dict):
        raise ValueError("输入需要 JSON 对象")
    deck, k = data.get('deck'), data.get('k')
    if type(k) is not int or not isinstance(deck, list) or any(type(v) is not int for v in deck):
        raise ValueError("需要整数 k 和无并列整数排列 deck")
    if sorted(deck) != list(range(1, len(deck)+1)):
        raise ValueError("deck 必须恰含 1 到 N，每个一次")
    return solve(len(deck),k), deck


def replay(p, deck):
    report(p)
    s = p.skips[0]
    selected = {}
    print("\n重放（在每项策略首次收下后停止展示其动作）")
    print("张   相对名次  立即胜率   等待胜率   逐时策略 / 纪录策略")
    for t,r in observations(deck):
        moves = []
        for name, accept in (("逐时",r <= p.cutoff[t]), ("纪录",t == p.n or (t > s and r == 1))):
            if name in selected:
                moves.append("已结束")
            elif accept:
                selected[name] = t
                moves.append("收下")
            else:
                moves.append("放弃")
        wait = p.wait[t] if t < p.n else "强收"
        print(f"{t:>2}   {r:>3}       {str(p.rewards[t][r]):<8}   {str(wait):<8}   {' / '.join(moves)}")
        if len(selected) == 2:
            break
    for name,t in selected.items():
        rank = deck[t-1]
        print(f"{name}在第 {t} 张选中全局第 {rank} 名，{'命中' if rank <= p.k else '失手'}。")


def play(p, seed):
    deck = list(range(1,p.n+1))
    random.Random(seed).shuffle(deck)
    print(f"共 {p.n} 张，收下一张全局前 {p.k} 即赢。a 收下，p 放弃。")
    for t,r in observations(deck):
        print(f"第 {t}/{p.n} 张，相对名次 {r}/{t}")
        if t == p.n:
            print("末张强制收下。")
        else:
            action = input("a / p > ").lower().strip()
            while action not in ("a","p"):
                action = input("请输入 a 收下或 p 放弃 > ").lower().strip()
            if action == "p":
                continue
        print(f"你在第 {t} 张收下全局第 {deck[t-1]} 名，{'命中' if deck[t-1] <= p.k else '失手'}。")
        return


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    for name in ('table','play'):
        cmd = commands.add_parser(name)
        cmd.add_argument('n',type=int)
        cmd.add_argument('k',type=int)
        if name == 'play':
            cmd.add_argument('--seed',type=int,default=None)
    commands.add_parser('replay').add_argument('file')
    args = parser.parse_args()
    try:
        if args.command == 'replay':
            replay(*load_deck(args.file))
        else:
            p = solve(args.n,args.k)
            if args.command == 'table':
                report(p)
            else:
                play(p,args.seed)
    except EOFError:
        parser.exit(2, "输入已结束。\n")
    except (ValueError,OSError) as exc:
        parser.exit(2, f"输入无法继续：{exc or '输入已结束'}\n")


if __name__ == '__main__':
    main()
