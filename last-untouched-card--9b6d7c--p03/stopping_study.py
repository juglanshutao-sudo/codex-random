"""Compare observed first-hit orders with the time-block count and the inverse shuffle."""
import argparse
from pathlib import Path

from experiment import partitions_of_word, required_prefix
from shuffle import Shuffle, encode_order, write_rows
from stopped import first_hits, summarize


def stopped_oracle(step, target, min_prefix):
    if target == 0:
        return int(step == 0 and min_prefix == 0)
    if step == 0 or min_prefix > target:
        return 0
    # The last draw is the new top label. Partition all earlier times into
    # target-1 blocks, whose latest times fix the other touched labels.
    return partitions_of_word(step - 1, target - 1)


def inverse_comparison(chain, fixed):
    # Here labels are 0..n-1 in initial order. Independent reverse kernel:
    # remove the top card and insert it into each possible slot.
    index = {order: i for i, order in enumerate(chain.orders)}
    inverse_indices, backward = [], []
    for order in chain.orders:
        inverse_indices.append(index[tuple(order.index(i) for i in chain.deck)])
        top, rest = order[0], order[1:]
        backward.append([index[rest[:i] + (top,) + rest[i:]] for i in range(chain.n)])
    counts = [1] + [0] * (len(chain.orders)-1)
    for stage in fixed:
        unequal = [i for i, (a, b) in enumerate(zip(stage.order_counts, counts)) if a != b]
        if any(a != counts[b] for a, b in zip(stage.order_counts, inverse_indices)):
            raise ValueError(f'反向洗牌逆置换核对失败 (n={chain.n}, t={stage.step})')
        i = unequal[0] if unequal else 0
        yield dict(n=chain.n, step=stage.step, compared=len(counts), total_words=stage.words,
                   same_label_mismatches=len(unequal), witness=encode_order(chain.orders[i]),
                   move_to_top_words=stage.order_counts[i], top_to_random_words=counts[i])
        if stage.step != fixed[-1].step:
            next_counts = [0] * len(counts)
            for weight, choices in zip(counts, backward):
                for j in choices:
                    next_counts[j] += weight
            counts = next_counts


def run(out):
    summary, inverse = [], []
    comparisons = 0
    for n in range(2, 8):
        chain = Shuffle(range(n))
        rank = {card: card for card in chain.deck}
        prefixes = [required_prefix(order, rank) for order in chain.orders]
        fixed = list(chain.stages(24))
        inverse.extend(inverse_comparison(chain, fixed))
        for target in (n-2, n-1, n):
            for first, original in zip(first_hits(chain, target, 24), fixed):
                t = first.step
                by_prefix = [stopped_oracle(t, target, k) for k in range(n)]
                if any(count != by_prefix[k] for count, k in zip(first.counts, prefixes)):
                    raise ValueError(f'停时联合计数核对失败 (n={n}, r={target}, t={t})')
                comparisons += len(first.counts)
                summary.append(summarize(chain, target, first, original))
    out.mkdir(exist_ok=True, parents=True)
    write_rows(out/'first-hit-sweep.csv', summary)
    write_rows(out/'reverse-kernel.csv', inverse)
    print(f'{len(summary)} 个停时格，{comparisons} 个联合频数与独立公式一致。')
    print(f'{len(inverse)} 个反向洗牌格，所有逐排列计数在取逆后相同。')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True, type=Path)
    run(parser.parse_args().out)
