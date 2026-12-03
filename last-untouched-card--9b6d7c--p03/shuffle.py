"""Exact finite random-to-top shuffle, using the Python standard library."""
import argparse
import csv
import json
import sys
from collections import Counter
from dataclasses import dataclass
from fractions import Fraction
from itertools import permutations
from pathlib import Path


@dataclass(frozen=True)
class Stage:
    step: int
    words: int
    order_counts: tuple
    touch_counts: tuple


class Shuffle:
    def __init__(self, deck):
        self.deck = tuple(deck)
        self.n = len(deck)
        self.orders = tuple(permutations(self.deck))
        index = {order: i for i, order in enumerate(self.orders)}
        self.reverse_index = index[self.deck[::-1]]
        self.targets = []
        for order in self.orders:
            moves = []
            for i, card in enumerate(order):
                target = (card,) + order[:i] + order[i + 1:]
                moves.append(index[target])
            self.targets.append(moves)

    def advance_orders(self, counts):
        result = [0] * len(counts)
        for weight, targets in zip(counts, self.targets):
            if weight:
                for target in targets:
                    result[target] += weight
        return result

    def stages(self, last_step):
        counts = [1] + [0] * (len(self.orders) - 1)
        touches = [1] + [0] * self.n
        words = 1
        for step in range(last_step + 1):
            yield Stage(step, words, tuple(counts), tuple(touches))
            if step < last_step:
                counts = self.advance_orders(counts)
                touches = advance_touches(touches, self.n)
                words *= self.n

    def metrics(self, stage):
        counts = stage.order_counts
        total = stage.words
        states = len(self.orders)
        minimum = min(counts)
        tv = Fraction(sum(abs(count * states - total) for count in counts), 2 * states * total)
        return {
            'n': self.n, 'step': stage.step, 'words': total, 'reachable': states - counts.count(0),
            'tv': tv, 'separation': 1 - Fraction(states * minimum, total),
            'tail_n_minus_1': Fraction(sum(stage.touch_counts[:self.n - 1]), total),
            'tail_n': Fraction(total - stage.touch_counts[self.n], total),
            'min_words': minimum, 'n_minimizers': counts.count(minimum),
            'one_minimizer': encode_order(self.orders[counts.index(minimum)]),
            'reverse_words': counts[self.reverse_index],
        }


def advance_touches(touches, n):
    result = [0] * (n + 1)
    for k, weight in enumerate(touches):
        result[k] += k * weight
        if k < n:
            result[k + 1] += (n - k) * weight
    return result


def encode_order(order):
    return json.dumps(order, ensure_ascii=False, separators=(',', ':'))


def read_request(path):
    request = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(request, dict) or set(request) != {'deck', 'steps'}:
        raise ValueError('JSON 对象须恰有 deck 和 steps 两项')
    deck, steps = request['deck'], request['steps']
    if not isinstance(deck, list) or not 1 <= len(deck) <= 7:
        raise ValueError('deck 须为含 1 至 7 张牌的数组')
    if any(not isinstance(name, str) or not name.strip() or not name.isprintable() for name in deck):
        raise ValueError('牌名须为非空、可打印字符串')
    if len(set(deck)) != len(deck):
        raise ValueError('每张牌须有唯一的名字')
    if type(steps) is not int or not 0 <= steps <= 100:
        raise ValueError('steps 须为 0 至 100 的整数')
    return deck, steps


def write_rows(path, rows):
    rows = iter(rows)
    first = next(rows)
    with path.open('w', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(first), lineterminator='\n')
        writer.writeheader()
        writer.writerow(first)
        writer.writerows(rows)


def touch_rows(n, stage):
    for k, count in enumerate(stage.touch_counts):
        yield dict(n=n, step=stage.step, touched=k, word_count=count, total_words=stage.words)


def histogram_rows(n, stage):
    for count, multiplicity in sorted(Counter(stage.order_counts).items()):
        yield dict(n=n, step=stage.step, words_per_order=count, num_orders=multiplicity,
                   total_words=stage.words)


def analyze(deck, steps, out=None):
    chain = Shuffle(deck)
    print('初始牌序（从顶向底） ' + encode_order(deck))
    print('  步  总变差   分离距离   未碰足 n−1 张   未碰足 n 张')
    metrics, touches, histogram = [], [], []
    for stage in chain.stages(steps):
        row = chain.metrics(stage)
        print(f"{stage.step:>3}  {row['tv']}   {row['separation']}   "
              f"{row['tail_n_minus_1']}   {row['tail_n']}")
        if out is not None:
            metrics.append(row)
            touches.extend(touch_rows(chain.n, stage))
            histogram.extend(histogram_rows(chain.n, stage))
    print(f"末步最难达到的排列共有 {row['n_minimizers']} 个，其中一个为 {row['one_minimizer']}。")
    print(f"它在 {stage.words} 条等可能历史中出现 {row['min_words']} 次。")
    if out is not None:
        out.mkdir(parents=True, exist_ok=True)
        write_rows(out / 'distances.csv', metrics)
        write_rows(out / 'touches.csv', touches)
        write_rows(out / 'multiplicities.csv', histogram)
        write_rows(out / 'final-orders.csv', (
            dict(order=encode_order(order), word_count=count, total_words=stage.words,
                 probability=Fraction(count, stage.words))
            for order, count in zip(chain.orders, stage.order_counts)))


def main():
    parser = argparse.ArgumentParser(description='以精确抽牌历史计数比较随机移顶洗牌的混合距离。')
    parser.add_argument('request', type=Path, help='含 deck 和 steps 的 JSON 文件')
    parser.add_argument('--out', type=Path, help='保存可重开的四张 CSV 表')
    args = parser.parse_args()
    try:
        deck, steps = read_request(args.request)
        analyze(deck, steps, args.out)
    except (ValueError, OSError) as exc:
        parser.exit(2, f'输入或输出错误：{exc}\n')


if __name__ == '__main__':
    main()
