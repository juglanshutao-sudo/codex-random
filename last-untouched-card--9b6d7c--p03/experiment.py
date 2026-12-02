"""Rebuild the preregistered sweep and check counts by a last-occurrence formula."""
import argparse
from fractions import Fraction
from math import comb, factorial, perm
from pathlib import Path

from shuffle import Shuffle, histogram_rows, touch_rows, write_rows


def partitions_of_word(t, k):
    # Onto maps from t draw positions to k ordered labels, divided by k!.
    onto = sum((-1) ** (k-j) * comb(k, j) * j**t for j in range(k + 1))
    return onto // factorial(k)


def required_prefix(order, index):
    """Minimum number of touched cards compatible with this final deck."""
    return max((i + 1 for i in range(len(order) - 1)
                if index[order[i]] > index[order[i + 1]]), default=0)


def run(out):
    metrics, touches, histograms, checks, cutoffs = [], [], [], [], []
    fields = ('tv', 'separation', 'tail_n_minus_1', 'tail_n')
    for n in range(2, 8):
        deck = tuple(str(i) for i in range(1, n + 1))
        chain = Shuffle(deck)
        rank = {card: i for i, card in enumerate(deck)}
        prefixes = [required_prefix(order, rank) for order in chain.orders]
        sizes = factorial(n)
        assert chain.advance_orders([1] * sizes) == [n] * sizes
        first = dict.fromkeys(fields)
        for stage in chain.stages(24):
            t = stage.step
            parts = [partitions_of_word(t, k) for k in range(n + 1)]
            prefix_totals = [sum(parts[k:]) for k in range(n + 1)]
            oracle = tuple(prefix_totals[k] for k in prefixes)
            touch_oracle = tuple(perm(n, k) * parts[k] for k in range(n + 1))
            row = chain.metrics(stage)
            assert sum(stage.order_counts) == sum(stage.touch_counts) == stage.words == n**t
            assert oracle == stage.order_counts and touch_oracle == stage.touch_counts
            assert row['reverse_words'] == row['min_words']
            checks.append(dict(n=n, step=t, orders_compared=sizes, touch_bins_compared=n+1,
                               order_count_sum=sum(stage.order_counts),
                               touch_count_sum=sum(stage.touch_counts), expected_words=n**t))
            for field in fields:
                if first[field] is None and row[field] <= Fraction(1, 4):
                    first[field] = t
            metrics.append(row)
            touches.extend(touch_rows(n, stage))
            histograms.extend(histogram_rows(n, stage))
        cutoffs.append(dict(n=n, **first))
    out.mkdir(parents=True, exist_ok=True)
    for filename, rows in [('distances', metrics), ('touches', touches),
                           ('multiplicities', histograms), ('cross-checks', checks),
                           ('quarter-threshold', cutoffs)]:
        write_rows(out / (filename + '.csv'), rows)
    equal = [(row['n'], row['step']) for row in metrics if row['separation'] == row['tv']]
    sep_eq = sum(row['separation'] == row['tail_n_minus_1'] for row in metrics)
    full_eq = sum(row['separation'] == row['tail_n'] for row in metrics)
    tv_less = sum(row['tv'] < row['separation'] for row in metrics)
    print(f'{len(metrics)} 个格子，分离距离等于 n−1 张尾概率 {sep_eq} 次，等于全触及尾概率 {full_eq} 次。')
    print(f'总变差严格低于分离距离 {tv_less} 次。二者相等的 (n,t) 为 {equal}')
    print(f'独立公式已逐项核对 {sum(c["orders_compared"] for c in checks)} 个排列计数。')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    run(parser.parse_args().out)
