"""Candle Invoice · Six-night solo dice ledger. Python 3.10+, standard library."""
import argparse
import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
import random
import sys

BASE = Path(__file__).resolve().parent
SHOPS = json.loads((BASE / 'examples/shops.json').read_text(encoding='utf8'))


@dataclass(frozen=True)
class State:
    wick: int
    wax: int
    sold: str = ''


@dataclass(frozen=True)
class Move:
    step: int
    gain: int
    order: str
    before: int
    spent: int
    melted: int
    state: State


def start(shop):
    return State(0, shop['stock'])


def moves(shop, state, night, pair):
    if len(pair) != 2 or any(type(d) is not int or not 1 <= d <= 6 for d in pair):
        raise ValueError('每夜必须有两枚 1–6 的骰子')
    if not 0 <= night < 6:
        raise ValueError('每局共六夜')
    for step in sorted(set(pair)):
        gain = sum(pair) - step
        wick = state.wick + step
        available = state.wax + gain
        offers = [('-', 0)]
        for code, _, lo, hi, cost, _ in shop['orders']:
            if code not in state.sold and lo <= wick <= hi and cost <= available:
                offers.append((code, cost))
        for code, cost in offers:
            melted = min(available - cost, shop['loss'][night])
            sold = state.sold if code == '-' else ''.join(sorted(state.sold + code))
            yield Move(step, gain, code, available, cost, melted,
                       State(wick, available - cost - melted, sold))


def total(shop, state):
    receipts = sum(row[5] for row in shop['orders'] if row[0] in state.sold)
    penalty = 2 * (len(shop['orders']) - len(state.sold))
    return receipts, penalty, receipts - penalty


def ceiling(shop, dice):
    """Full-knowledge ceiling for a fixed roll sequence, including short test games."""
    @lru_cache(maxsize=None)
    def visit(night, state):
        if night == len(dice):
            return total(shop, state)[2]
        return max(visit(night + 1, move.state) for move in moves(shop, state, night, dice[night]))
    return visit(0, start(shop))


def decode_move(shop, state, night, pair, choice):
    if not isinstance(choice,list) or len(choice)!=2 or type(choice[0]) is not int or not isinstance(choice[1],str):
        raise ValueError(f'第 {night+1} 夜的选择须是 [燃骰数字, 单号]')
    for move in moves(shop, state, night, pair):
        if [move.step, move.order] == choice:
            return move
    raise ValueError(f'第 {night+1} 夜不能执行 {choice!r}')


def replay(record):
    shop = SHOPS[record['shop']]
    dice, choices = record['dice'], record['choices']
    if len(dice) != 6 or len(choices) != 6:
        raise ValueError('完整记录需要六夜的骰子与选择')
    state = start(shop)
    trace = []
    for night, (pair, choice) in enumerate(zip(dice, choices)):
        move = decode_move(shop, state, night, pair, choice)
        trace.append(move)
        state = move.state
    return shop, trace


def write_record(path, record):
    # Exclusive creation preserves other games, including concurrent plays.
    with path.open('x', encoding='utf8') as handle:
        json.dump(record, handle, ensure_ascii=False, indent=2)
        handle.write('\n')


def display(shop, trace):
    print('夜 | 燃骰 蜡骰 | 燃线 入库后 | 单 耗蜡 熔损 | 结存')
    for i, m in enumerate(trace, 1):
        print(f'{i:2} | {m.step:4} {m.gain:4} | {m.state.wick:4} {m.before:6} | '
              f'{m.order:2} {m.spent:4} {m.melted:4} | {m.state.wax:4}')
    receipts, penalty, net = total(shop, trace[-1].state)
    print(f'收入 {receipts} − 违单 {penalty} = 净收 {net}；目标 {shop["target"]}。'
          + ('柜台续租。' if net >= shop['target'] else '柜台未续租。'))


def table_roll():
    while True:
        raw = input('实骰点数（例 2 6） > ').split()
        if len(raw) == 2 and all(d in '123456' and len(d)==1 for d in raw):
            return [int(d) for d in raw]
        print('请抄录两枚 1–6 的点数，两数之间留空格。')


def play(args):
    shop = SHOPS[args.shop]
    if args.save and args.save.exists():
        raise ValueError(f'{args.save} 已存在，请使用新的记录名')
    rng = random.Random(args.seed)
    state = start(shop)
    record = {'shop': args.shop, 'dice': [], 'choices': []}
    print(shop['title'], '| 初蜡', state.wax, '| 六夜熔损', *shop['loss'], '| 目标',shop['target'])
    for code, name, lo, hi, cost, reward in shop['orders']:
        print(f'{code} {name}  燃线 {lo}–{hi}  用蜡 {cost}  收 {reward}')
    for night in range(6):
        pair = table_roll() if args.table else [rng.randint(1, 6), rng.randint(1, 6)]
        print(f'第 {night+1} 夜 · 骰 {pair} · 燃线 {state.wick} · 结存 {state.wax} · 已交 {state.sold or "无"}')
        variants = list(moves(shop, state, night, pair))
        for step in sorted(set(pair)):
            group = [m for m in variants if m.step == step]
            m = group[0]
            print(f'  燃骰 {step} → 燃线 {m.state.wick}，入库后 {m.before}；可选', *[m.order for m in group])
        while True:
            prompt = '燃骰及单号（例 3 A 或 3 -）'
            if night >= 3:
                prompt += '；? 算平均净收，?租 算续租率'
            raw = input(prompt + ' > ').split()
            if night >= 3 and raw in (['?'], ['?租']):
                from endgame import show
                show(shop,state,night,pair,'lease' if raw==['?租'] else 'coins')
                continue
            try:
                if len(raw) != 2:
                    raise ValueError()
                choice = [int(raw[0]), raw[1].upper()]
                chosen = decode_move(shop, state, night, pair, choice)
                break
            except ValueError:
                print('从上方可选项中输入燃骰和单号。')
        state = chosen.state
        record['dice'].append(pair)
        record['choices'].append(choice)
        print(f'记账 {choice[0]} {choice[1]} · 用蜡 {chosen.spent} · 实熔 {chosen.melted} · 结存 {state.wax}')
    display(*replay(record))
    if args.save:
        write_record(args.save, record)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    commands = p.add_subparsers(dest='mode', required=True)
    game = commands.add_parser('play', help='逐夜掷骰，选择燃骰和订单')
    game.add_argument('shop', choices=SHOPS)
    rolls = game.add_mutually_exclusive_group()
    rolls.add_argument('--seed', type=int)
    rolls.add_argument('--table', action='store_true', help='逐夜抄入两枚实骰的点数')
    game.add_argument('--save', type=Path)
    review = commands.add_parser('replay', help='复核已填六夜账本')
    review.add_argument('record', type=Path)
    review.add_argument('--ceiling', action='store_true', help='看完全骰串后的事后最高分')
    args = p.parse_args()
    try:
        if args.mode == 'play':
            play(args)
        else:
            record = json.loads(args.record.read_text(encoding='utf8'))
            shop, trace = replay(record)
            display(shop, trace)
            if args.ceiling:
                print('事后上界（预知全部六夜骰串）', ceiling(shop, record['dice']))
    except (OSError, KeyError, ValueError, TypeError, EOFError) as exc:
        sys.exit(f'无法完成本局：{exc}')


if __name__ == '__main__':
    main()
