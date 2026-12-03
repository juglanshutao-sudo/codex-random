"""Decimal leading digits with certified integer enclosures and exact support."""
import argparse
import json
import math
import random
import statistics
from collections import Counter
from pathlib import Path


def core(base):
    while base % 10 == 0:
        base //= 10
    return base


def multiply(left, right, precision):
    """Both endpoints share one omitted power of ten. Round outwards."""
    lo, hi = left[0] * right[0], left[1] * right[1]
    excess = len(str(hi)) - precision
    if excess <= 0:
        return lo, hi
    scale = 10 ** excess
    return lo // scale, (hi + scale - 1) // scale


def leading_digit(value, exponent):
    """value is the base with trailing tens removed (which preserves digits)."""
    if value == 1 or exponent == 0:
        return 1
    precision = 28
    while True:
        interval = (1, 1)
        factor = (value, value)
        remaining = exponent
        while remaining:
            if remaining & 1:
                interval = multiply(interval, factor, precision)
            remaining //= 2
            if remaining:
                factor = multiply(factor, factor, precision)
        lo, hi = map(str, interval)
        if len(lo) == len(hi) and lo[0] == hi[0]:
            return int(lo[0])
        precision *= 2


def predictions(base):
    """Return flat row-major rotation and product matrices, ordered 1..9."""
    if core(base) == 1:
        atom = [1.0] + [0.0] * 80
        return atom, list(atom)
    # Move the input significand interval [i,i+1) by multiplication.
    # Endpoints use a common integer scale. Even exact touching gives zero.
    scale = 10 ** (len(str(base)) - 1)
    rotation = []
    for i in range(1, 10):
        for j in range(1, 10):
            length = 0.0
            for decade in (scale, 10 * scale):
                lo = max(i * base, j * decade)
                hi = min((i + 1) * base, (j + 1) * decade)
                if lo < hi:
                    length += math.log1p((hi - lo) / lo) / math.log(10)
            rotation.append(length)
    marginals = [math.log1p(1 / i) / math.log(10) for i in range(1, 10)]
    return rotation, [p * q for p in marginals for q in marginals]


def count_pairs(digits):
    counts = [0] * 81
    for first, second in zip(digits, digits[1:]):
        counts[(first - 1) * 9 + second - 1] += 1
    return counts


def distance(counts, model):
    total = sum(counts)
    return 0.5 * math.fsum(abs(c / total - p) for c, p in zip(counts, model))


def cell(index):
    i, j = divmod(index, 9)
    return [i + 1, j + 1]


def matrix(flat):
    return [flat[i:i + 9] for i in range(0, 81, 9)]


def run(base, start, length, seed, repetitions):
    value = core(base)
    digits = [leading_digit(value, n) for n in range(start, start + length)]
    observed = count_pairs(digits)
    rotation, product = predictions(base)
    histogram = Counter(digits)
    marginals = [histogram[i] for i in range(1, 10)]
    conditional = [a * (b - (i == j)) / (length * (length - 1))
                   for i, a in enumerate(marginals) for j, b in enumerate(marginals)]
    rng = random.Random(seed)
    shuffles = []
    for _ in range(repetitions):
        shuffled = digits.copy()
        rng.shuffle(shuffled)
        if Counter(shuffled) != histogram:
            raise RuntimeError("Permutation failed to preserve digit counts")
        counts = count_pairs(shuffled)
        shuffles.append(dict(counts_row_major=counts,
                             tv_product=distance(counts, product),
                             tv_conditional=distance(counts, conditional)))
    ordered_tv = sorted(row['tv_product'] for row in shuffles)
    return dict(schema=1, base=base, start=start, length=length, seed=seed,
                repetitions=repetitions, digits=''.join(map(str, digits)),
                digit_counts=marginals, observed=matrix(observed), rotation=matrix(rotation),
                product=matrix(product), permutation_expectation=matrix(conditional),
                forbidden=[cell(i) for i, p in enumerate(rotation) if p == 0],
                missing_possible=[cell(i) for i, p in enumerate(rotation) if p > 0 and observed[i] == 0],
                tv_rotation=distance(observed, rotation), tv_product=distance(observed, product),
                shuffled_tv_product=dict(mean=statistics.mean(ordered_tv),
                                         p05=ordered_tv[math.ceil(.05 * repetitions) - 1],
                                         p95=ordered_tv[math.ceil(.95 * repetitions) - 1]),
                shuffles=shuffles)


def describe(result):
    print(f"a={result['base']}   n₀={result['start']}   N={result['length']}   "
          f"相邻对 {result['length'] - 1}   重排 {result['repetitions']} 次")
    print("原序列前 40 位", result['digits'][:40])
    print("观察频数（行=当前位，列=下一位）")
    print('     ' + ''.join(f'{j:7}' for j in range(1, 10)))
    for i, row in enumerate(result['observed'], 1):
        print(f'{i:3} |' + ''.join(f'{v:7}' for v in row))
    print(f"理论禁现 {len(result['forbidden'])} 对，可现但未见 {len(result['missing_possible'])} 对")
    print(f"TV（原序列，旋转） {result['tv_rotation']:.6f}    "
          f"TV（原序列，乘积） {result['tv_product']:.6f}")
    summary = result['shuffled_tv_product']
    print(f"TV（重排，乘积） 均值 {summary['mean']:.6f}   "
          f"第 5–95 百分位 [{summary['p05']:.6f}, {summary['p95']:.6f}]")


def main():
    parser = argparse.ArgumentParser(description="连续整数幂首位转移和固定频数重排实验")
    parser.add_argument('--base', type=int, default=2, help='正整数底数，1 至 10^18')
    parser.add_argument('--start', type=int, default=0, help='首个指数，0 至 10^18')
    parser.add_argument('--length', type=int, default=1000, help='幂的数目，2 至 100000')
    parser.add_argument('--seed', type=int, default=20261202)
    parser.add_argument('--shuffles', type=int, default=200, help='不放回重排次数，1 至 1000')
    parser.add_argument('--out', type=Path, help='保存完整 UTF-8 JSON 供复算')
    args = parser.parse_args()
    if not 1 <= args.base <= 10**18:
        parser.error('底数必须在 [1, 10^18] 内')
    if not 0 <= args.start <= 10**18:
        parser.error('起始指数必须在 [0, 10^18] 内')
    if not 2 <= args.length <= 100000:
        parser.error('序列长度必须在 [2, 100000] 内')
    if not 1 <= args.shuffles <= 1000:
        parser.error('重排次数必须在 [1, 1000] 内')
    result = run(args.base, args.start, args.length, args.seed, args.shuffles)
    if args.out:
        try:
            args.out.write_text(json.dumps(result, ensure_ascii=False, separators=(',', ':')) + '\n',
                                encoding='utf-8')
        except OSError as err:
            parser.exit(2, f'无法写入 {args.out}：{err}\n')
    describe(result)


if __name__ == '__main__':
    main()
