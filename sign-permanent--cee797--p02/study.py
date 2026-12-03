#!/usr/bin/env python3
"""Run reproducible signing trials against an exact matching count."""
import argparse
import csv
import gzip
import hashlib
import io
import json
import random
import sys
from contextlib import ExitStack
from decimal import Decimal, MAX_EMAX, MIN_EMIN, localcontext
from fractions import Fraction
from pathlib import Path

from permanent import determinant, matchings, score_law, suite


def cli():
    parser = argparse.ArgumentParser(description='随机符号行列式平方与精确完美匹配计数')
    source = parser.add_mutually_exclusive_group()
    source.add_argument('--n', type=int, help='默认图族每侧顶点数，至少 4，默认 8')
    source.add_argument('--matrix', type=Path, help='自定义非空 0/1 方阵 JSON 文件')
    parser.add_argument('--budgets', default='1,4,16,64', help='逗号分隔的每次重复抽样预算')
    parser.add_argument('--repeats', type=int, default=96, help='独立重复数')
    parser.add_argument('--seed', type=int, default=20261202)
    parser.add_argument('--exact-rank', type=int, default=12, help='全分布枚举的最大弦数')
    parser.add_argument('--out', type=Path, default=Path('run'), help='实验输出目录')
    args = parser.parse_args()
    try:
        budgets = sorted(set(int(b) for b in args.budgets.split(',')))
        if min(budgets) < 1 or args.repeats < 1 or args.exact_rank < 0:
            raise ValueError('预算、重复数须为正整数，枚举上限须非负')
        if args.matrix:
            m = json.loads(args.matrix.read_text())
            if not isinstance(m, list) or not m or any(
                not isinstance(r, list) or len(r) != len(m)
                or any(type(v) is not int or v not in (0, 1) for v in r) for r in m
            ):
                raise ValueError('矩阵须为非空方阵，仅接受整数 0 与 1')
            cases = [('custom', m, None)]
        else:
            n = 8 if args.n is None else args.n
            if n < 4:
                raise ValueError('图族每侧至少需要 4 个顶点')
            cases = list(suite(n))
        run(args.out, cases, budgets, args.repeats, args.seed, args.exact_rank)
    except (ValueError, OSError) as exc:
        parser.exit(2, f'输入或输出错误：{exc}\n')


def reference(matrix, count, components, max_rank):
    rank, dist = score_law(matrix, max_rank)
    if dist is not None:
        outcomes = sum(dist.values())
        mean = Fraction(sum(x * f for x, f in dist.items()), outcomes)
        if mean != count:
            raise ArithmeticError('精确符号均值与子集 DP 不一致')
        var = Fraction(sum((x - count) ** 2 * f for x, f in dist.items()), outcomes)
        p0 = Fraction(dist[0], outcomes)
    elif components is not None:
        var = count ** 2 * (2 ** components - 1)
        p0 = Fraction(2 ** components - 1, 2 ** components)
    else:
        var = p0 = None
    if components is not None:
        c = components
        if count != 2 ** c or var != count ** 2 * (2 ** c - 1) or p0 != 1 - Fraction(1, 2 ** c):
            raise ArithmeticError('解析环族公式与枚举或 DP 不一致')
    return rank, dist, var, p0


def all_zero_probability(base, budget):
    """Decimal display; the CSV also gives the exact base and integer exponent."""
    if base is None:
        return ''
    with localcontext() as ctx:
        ctx.prec = 24
        ctx.Emax, ctx.Emin = MAX_EMAX, MIN_EMIN
        return (Decimal(base.numerator) / Decimal(base.denominator)) ** budget


def write_csv(stack, path, fields):
    formatter = csv.writer(stack.enter_context(path.open('w', newline='', encoding='utf-8')))
    formatter.writerow(fields.split())
    return formatter


def run(out, cases, budgets, repeats, seed, max_rank):
    out.mkdir(parents=True, exist_ok=True)
    manifest = dict(seed=seed, repeats=repeats, budgets=budgets, exact_rank=max_rank,
                    stream='sha256-v1 + Python random.Random.getrandbits(1)', cases={})
    with ExitStack() as stack:
        file = stack.enter_context((out / 'draws.csv.gz').open('wb'))
        compressed = stack.enter_context(gzip.GzipFile(filename='', fileobj=file, mode='wb', mtime=0))
        writer = csv.writer(stack.enter_context(io.TextIOWrapper(compressed, encoding='utf-8', newline='')))
        writer.writerow(('case', 'repeat', 'draw', 'det', 'score'))
        reps = write_csv(stack, out / 'repeats.csv',
                         'case repeat budget score_sum mean relative_error all_zero')
        summary = write_csv(stack, out / 'summary.csv', 'case n truth budget repeats observed_mean '
                            'observed_relative_mse theory_relative_mse observed_all_zero theory_all_zero theory_single_p_zero')
        for label, matrix, components in cases:
            count = matchings(matrix)
            rank, dist, var, p0 = reference(matrix, count, components, max_rank)
            manifest['cases'][label] = dict(matrix=matrix, truth=count, row_degrees=list(map(sum, matrix)),
                                            col_degrees=list(map(sum, zip(*matrix))), cycle_components=components,
                                            cycle_rank=rank, gauge_distribution=dist,
                                            single_variance=None if var is None else str(var),
                                            single_p_zero=None if p0 is None else str(p0))
            errors = {b: [0, 0, 0] for b in budgets}
            graph_key = json.dumps(matrix, separators=(',', ':'))
            edges = [(i, j) for i, row in enumerate(matrix) for j, v in enumerate(row) if v]
            signed = [[0] * len(matrix) for _ in matrix]
            for repeat in range(1, repeats + 1):
                digest = hashlib.sha256(f'{seed}|{graph_key}|{repeat}'.encode()).digest()
                rng = random.Random(int.from_bytes(digest, 'big'))
                total = 0
                for draw in range(1, budgets[-1] + 1):
                    for i, j in edges:
                        signed[i][j] = 1 if rng.getrandbits(1) else -1
                    det = determinant(signed)
                    score = det * det
                    writer.writerow((label, repeat, draw, det, score))
                    total += score
                    if draw in errors:
                        difference = total - count * draw
                        acc = errors[draw]
                        acc[0] += total
                        acc[1] += difference ** 2
                        acc[2] += int(total == 0)
                        reps.writerow((label, repeat, draw, total, total / draw,
                                       difference / (count * draw) if count else '', int(total == 0)))
            for b in budgets:
                summed, squares, zeros = errors[b]
                summary.writerow((label, len(matrix), count, b, repeats, summed / (repeats * b),
                                  squares / (repeats * (b * count) ** 2) if count else '',
                                  float(var / (b * count ** 2)) if count and var is not None else '',
                                  zeros / repeats, all_zero_probability(p0, b), str(p0) if p0 is not None else ''))
            print(f'{label:<22} n={len(matrix)}  P={count}  rank={rank}  Pr[X=0]={p0}')
    (out / 'cases.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print(f'结果目录 {out}')


if __name__ == '__main__':
    cli()
