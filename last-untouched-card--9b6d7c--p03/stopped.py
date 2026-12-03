"""Count first hits jointly with the deck observed at that instant."""
import argparse
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path

from shuffle import Shuffle, encode_order, read_request, write_rows


@dataclass(frozen=True)
class HitStep:
    step: int
    counts: tuple
    surviving: int


def first_hits(chain, target, horizon):
    if not 0 <= target <= chain.n:
        raise ValueError('目标张数须在 0 与牌数之间')
    size = len(chain.orders)
    hits = [0] * size
    active = {}
    if target == 0:
        hits[0] = 1
    else:
        active[(0, 0)] = 1
    yield HitStep(0, tuple(hits), sum(active.values()))

    for t in range(1, horizon + 1):
        hits = [0] * size
        continued = {}
        for (order, k), count in active.items():
            # The k already touched cards are exactly the current top k.
            for pos, successor in enumerate(chain.targets[order]):
                new_k = k + int(pos >= k)
                if new_k == target:
                    hits[successor] += count
                else:
                    state = (successor, new_k)
                    continued[state] = continued.get(state, 0) + count
        surviving = sum(continued.values())
        if surviving + sum(hits) != chain.n * sum(active.values()):
            raise ValueError(f'首次停时路径数不守恒 (t={t})')
        yield HitStep(t, tuple(hits), surviving)
        active = continued


def summarize(chain, target, first, fixed):
    if first.surviving != sum(fixed.touch_counts[:target]):
        raise ValueError(f'停时生存数与触牌链不符 (t={first.step})')
    total_hits = sum(first.counts)
    size = len(chain.orders)
    tv = sep = None
    if total_hits:
        tv = Fraction(sum(abs(size * c - total_hits) for c in first.counts), 2 * size * total_hits)
        sep = 1 - Fraction(size * min(first.counts), total_hits)
    fixed_metrics = chain.metrics(fixed)
    return dict(n=chain.n, target=target, step=first.step, total_words=fixed.words,
                hit_words=total_hits, hit_probability=Fraction(total_hits, fixed.words),
                surviving_words=first.surviving, survival=Fraction(first.surviving, fixed.words),
                orders_at_hit=size - first.counts.count(0), min_hit_words=min(first.counts),
                max_hit_words=max(first.counts), conditional_tv=tv, conditional_separation=sep,
                fixed_tv=fixed_metrics['tv'], fixed_separation=fixed_metrics['separation'])


def analyze(deck, steps, target, out):
    chain = Shuffle(deck)
    summary, batches = [], []
    print(f'从顶向底 {encode_order(deck)}；首次选中 {target} 张不同的牌时观察。')
    print('步数   恰好停下概率   仍未停概率   临停总变差   固定步总变差')
    for first, fixed in zip(first_hits(chain, target, steps), chain.stages(steps)):
        row = summarize(chain, target, first, fixed)
        conditional_tv = row['conditional_tv'] if row['hit_words'] else '无停时样本'
        print(f"{first.step:>3}   {row['hit_probability']}   {row['survival']}   "
              f"{conditional_tv}   {row['fixed_tv']}")
        if out is not None:
            summary.append(row)
            batches.append(first)
    if out is not None:
        out.mkdir(parents=True, exist_ok=True)
        write_rows(out / 'first-hits.csv', summary)
        write_rows(out / 'stopped-orders.csv', (
            dict(step=h.step, order=encode_order(order), hit_word_count=count,
                 joint_probability=Fraction(count, row['total_words']),
                 conditional_probability=Fraction(count, row['hit_words']) if row['hit_words'] else None)
            for h, row in zip(batches, summary)
            for order, count in zip(chain.orders, h.counts)))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='在首次碰足指定张数的一步观察牌序和停时的联合分布。')
    parser.add_argument('request', type=Path, help='含 deck、steps 的 JSON 文件')
    parser.add_argument('--target', type=int, help='首次碰足的张数，默认 n−1')
    parser.add_argument('--out', type=Path, help='写入逐步汇总和每个排列的联合计数')
    args = parser.parse_args()
    try:
        deck, steps = read_request(args.request)
        analyze(deck, steps, len(deck)-1 if args.target is None else args.target, args.out)
    except (ValueError, OSError) as exc:
        parser.exit(2, f'输入或输出错误：{exc}\n')
