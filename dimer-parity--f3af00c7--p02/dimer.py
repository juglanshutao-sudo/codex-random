"""Irreversible random sequential adsorption of dimers on a blocked ring."""
import argparse
from collections import Counter
import csv
from fractions import Fraction
import hashlib
import json
from math import hypot, sqrt
from pathlib import Path
import random
from statistics import mean, stdev
from tempfile import TemporaryDirectory

from terminal import distribution_diagnostics


def path_expectations(limit):
    """U(n) = 2 + 2/(n-1) * sum(U(i) for i in 0..n-2)."""
    table = [Fraction(0), Fraction(0)]
    prefix = Fraction(0)
    for n in range(2, limit + 1):
        prefix += table[n - 2]
        table.append(2 + 2 * prefix / (n - 1))
    return table


def geometry(gaps):
    cells = []
    for length in gaps:
        cells.extend([-1] + [0] * length)
    # Cut inside the first gap so ordinary runs exercise the closing ring edge.
    return cells[2:] + cells[:2]


def deposit(cells, order):
    final = cells.copy()
    for i in order:
        j = (i + 1) % len(cells)
        if final[i] == final[j] == 0:
            final[i] = final[j] = 1
    return final


def trial_rng(label, gaps, master, rep):
    key = json.dumps([label, gaps, master, rep], separators=(',', ':')).encode()
    return random.Random(int.from_bytes(hashlib.sha256(key).digest(), 'big'))


def sample(label, gaps, seeds, reps, rows):
    initial = geometry(gaps)
    free = sum(gaps)
    capacity = sum(n - n % 2 for n in gaps)
    table = path_expectations(max(gaps))
    exact = sum(table[n] for n in gaps)
    samples, by_seed = [], {}
    for seed in seeds:
        draws = []
        for rep in range(reps):
            order = list(range(len(initial)))
            trial_rng(label, gaps, seed, rep).shuffle(order)
            final = deposit(initial, order)
            occupied = final.count(1)
            if occupied > capacity or any(final[i - 1] == final[i] == 0 for i in order):
                raise RuntimeError('Invalid jammed state')
            rows.append((label, seed, rep, occupied))
            draws.append(occupied)
        samples.extend(draws)
        by_seed[str(seed)] = mean(draws)
    observed = mean(samples)
    se = stdev(samples) / sqrt(len(samples))
    return dict(label=label, gaps=gaps, free_sites=free, total_sites=len(initial),
                trials=len(samples), capacity_sites=capacity, capacity_free_pct=100*capacity/free,
                exact_sites=str(exact), exact_free_pct=100*float(exact)/free,
                observed_sites=observed, observed_free_pct=100*observed/free,
                observed_ring_pct=100*observed/len(initial), exact_ring_pct=100*float(exact)/len(initial),
                exact_acceptance_loss_sites=str(capacity-exact),
                observed_acceptance_loss_sites=capacity-observed, se_sites=se,
                mc_four_se_check=abs(observed-float(exact)) <= 4*se + 1e-12,
                by_seed_sites=by_seed)


def compare(m, a, b):
    free = a['free_sites']
    exact = 100 * (Fraction(a['exact_sites']) - Fraction(b['exact_sites'])) / free
    observed = 100 * (a['observed_sites'] - b['observed_sites']) / free
    error = 100 * hypot(a['se_sites'], b['se_sites']) / free
    return dict(mean_gap=m, exact_difference_pp=str(exact), observed_difference_pp=observed,
                independent_95pct_ci_pp=[observed-1.96*error, observed+1.96*error],
                threshold_5pp_met=exact >= 5)


def report(layouts, contrasts, reps, seeds, exploratory=False):
    lines = ['# 阻塞环上的二聚体实验', '',
             f'每个布局用种子 {", ".join(map(str,seeds))}，每种子 {reps} 次整环排列。', '',
             '|布局|自由格 / 全环|容量（格）|解析占用（格）|模拟占用（格）|解析自由格覆盖率|模拟自由格覆盖率|模拟全环覆盖率|模拟接受损失（格）|',
             '|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for a in layouts:
        lines.append('|{label}|{free_sites} / {total_sites}|{capacity_sites}|{exact_sites}|'
                     '{observed_sites:.4f}|{exact_free_pct:.3f}%|{observed_free_pct:.3f}%|'
                     '{observed_ring_pct:.3f}%|{observed_acceptance_loss_sites:.4f}|'.format(**a))
    if contrasts:
        if exploratory:
            lines.extend(['', '事后探索，8 个阻塞格。表中第一种布局减去第二种布局。5 个百分点作为描述性参照。', '',
                          '|布局对比|平均空档|解析差值（百分点）|模拟差值（百分点）|近似 95% 区间|解析差值 ≥ 5|',
                          '|---|---:|---:|---:|---|---|'])
        else:
            lines.extend(['', '均匀布局减去混合布局，单位均为百分点。', '',
                          '|平均空档|解析差值|模拟差值|独立样本近似 95% 区间|解析差值 ≥ 5|',
                          '|---:|---:|---:|---|---|'])
    for c in contrasts:
        low, high = c['independent_95pct_ci_pp']
        diff = Fraction(c['exact_difference_pp'])
        verdict = '支持' if c['threshold_5pp_met'] else '反驳'
        if exploratory:
            verdict = '达到' if c['threshold_5pp_met'] else '低于'
        pair = f"|{c['first']} − {c['second']}" if exploratory else ''
        lines.append(f"{pair}|{c['mean_gap']}|{diff} ≈ {float(diff):.4f}|{c['observed_difference_pp']:.4f}|"
                     f"[{low:.4f}, {high:.4f}]|{verdict}|")
    lines.extend(['', '均值差区间只衡量蒙特卡洛误差。每个布局的自由格总数、环长和种子分层结果都记录在 summary.json。', '',
                  '|布局|空档（沿环顺序）|逐主种子平均占用（格）|模拟均值在解析值四个标准误内|',
                  '|---|---|---|---|'])
    for a in layouts:
        seed_results = ', '.join(f'{s} → {v:.3f}' for s,v in a['by_seed_sites'].items())
        lines.append(f"|{a['label']}|{', '.join(map(str,a['gaps']))}|{seed_results}|"
                     f"{'是' if a['mc_four_se_check'] else '否，需调查'}|")
    if exploratory:
        lines.extend(['', '等方差偶数布局与奇数布局的空档方差均为 1 格²，四阶中心矩分别为 4 与 1 格⁴。'
                      '均匀布局方差为 0。以上对照限定在列出的长度多重集。', '',
                      '|布局|终态占用精确方差（格²）|理论 / 样本均值标准误（格）|达到容量的概率|',
                      '|---|---:|---:|---:|'])
        for a in layouts:
            d = a['terminal_distribution']
            p = Fraction(d['probability_at_capacity'])
            lines.append(f"|{a['label']}|{d['variance_sites_squared']}|{d['predicted_mc_se_sites']:.4f}"
                         f" / {a['se_sites']:.4f}|{100*float(p):.3f}%|")
        lines.extend(['', 'summary.json 保存每种可能终态占用数的精确概率与实测频数。'
                      '短跨度路径穷举当前可行的下一次落子，然后对独立空档做卷积。'])
        for contrast in contrasts:
            exact = float(Fraction(contrast['exact_difference_pp']))
            low, high = contrast['independent_95pct_ci_pp']
            pair_name = f"{contrast['first']} − {contrast['second']}"
            if not low <= exact <= high:
                lines.append(f'- {pair_name} 的 95% 模拟区间未包含解析差值，已保留全部试次。')
            if exact * contrast['observed_difference_pp'] < 0:
                lines.append(f'- {pair_name} 的模拟点估计与解析差值异号。')
    return '\n'.join(lines) + '\n'


def save_output(destination, rows, summary, markdown):
    """Make the complete bundle visible in a single same-filesystem rename."""
    try:
        destination.parent.mkdir(parents=True, exist_ok=True)
    except (FileExistsError, NotADirectoryError) as exc:
        raise NotADirectoryError(f'父路径中包含普通文件：{destination.parent}') from exc
    with TemporaryDirectory(dir=destination.parent, prefix='.dimer-') as temp:
        staging = Path(temp) / 'result'
        staging.mkdir()
        with (staging/'trials.csv').open('w', newline='', encoding='utf-8') as stream:
            writer = csv.writer(stream, lineterminator='\n')
            writer.writerow(['layout', 'master_seed', 'replicate', 'occupied_sites'])
            writer.writerows(rows)
        (staging/'summary.json').write_text(
            json.dumps(summary, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        (staging/'report.md').write_text(markdown, encoding='utf-8')
        if destination.exists() or destination.is_symlink():
            raise FileExistsError(f'输出路径已存在：{destination}')
        staging.rename(destination)


def numbers(value):
    try:
        return [int(item) for item in value.split(',')]
    except ValueError as exc:
        raise argparse.ArgumentTypeError('请填写以逗号分隔的整数') from exc


def main():
    parser = argparse.ArgumentParser(description='比较有限阻塞环的随机二聚体堵塞覆盖率')
    sub = parser.add_subparsers(dest='action', required=True)
    study = sub.add_parser('study', help='比较均匀与混合布局')
    study.add_argument('--means', type=numbers, default=[4, 6])
    study.add_argument('--blocks', type=int, default=8)
    manual = sub.add_parser('layout', help='实验指定的沿环空档')
    manual.add_argument('--gaps', type=numbers, required=True)
    explore = sub.add_parser('explore', help='八个空档的等方差探索性对照')
    explore.set_defaults(means=[4, 6, 8])
    for entry in (study, manual, explore):
        entry.add_argument('--reps', type=int, default=400, help='每个主种子的独立重复数')
        entry.add_argument('--seeds', type=numbers, default=[17, 83, 907])
        entry.add_argument('--out', type=Path, help='将报告、CSV 与 JSON 写入新目录')
    explore.set_defaults(seeds=[101, 503, 4019])
    args = parser.parse_args()
    if args.reps < 2 or len(set(args.seeds)) != len(args.seeds):
        parser.error('每种子至少两次重复，主种子需互异')
    if args.out and args.out.exists():
        parser.error('--out 已存在，请使用新目录')
    plans = []
    if args.action == 'study':
        if args.blocks < 2 or args.blocks % 2 or len(set(args.means)) != len(args.means):
            parser.error('阻塞点数应为正偶数，平均空档值须互异')
        for m in args.means:
            if m < 2 or m % 2:
                parser.error('每个平均空档应为大于等于 2 的偶数')
            plans.extend([(f'm{m}-uniform', [m]*args.blocks),
                          (f'm{m}-mixed', [m-1, m+1]*(args.blocks//2))])
    elif args.action == 'explore':
        for m in args.means:
            plans.extend([(f'm{m}-matched-even', [m-2] + [m]*6 + [m+2]),
                          (f'm{m}-odd', [m-1, m+1]*4),
                          (f'm{m}-explore-uniform', [m]*8)])
    else:
        if not args.gaps or min(args.gaps)<0 or sum(args.gaps)==0:
            parser.error('空档长度须非负且至少有一个自由格')
        plans.append(('custom', args.gaps))
    rows = []
    layouts = [sample(label, gaps, args.seeds, args.reps, rows) for label, gaps in plans]
    contrasts = []
    if args.action == 'study':
        contrasts = [compare(m, layouts[2*i], layouts[2*i+1]) for i,m in enumerate(args.means)]
    elif args.action == 'explore':
        histograms = {a['label']: Counter() for a in layouts}
        for label, _, _, occupied in rows:
            histograms[label][occupied] += 1
        for a in layouts:
            a['terminal_distribution'] = distribution_diagnostics(a, histograms[a['label']])
        for i, m in enumerate(args.means):
            even, odd, uniform = layouts[3*i:3*i+3]
            for group in (even, uniform):
                result = compare(m, group, odd)
                result.update(first=group['label'], second=odd['label'])
                contrasts.append(result)
    markdown = report(layouts, contrasts, args.reps, args.seeds, exploratory=args.action=='explore')
    if args.out:
        summary = dict(reps_per_seed=args.reps, seeds=args.seeds, layouts=layouts, contrasts=contrasts)
        try:
            save_output(args.out, rows, summary, markdown)
        except OSError as exc:
            parser.exit(2, f'输出失败（{args.out}）：{exc.strerror or exc}。请指定可写的新目录。\n')
    print(markdown, end='')


if __name__ == '__main__':
    main()
