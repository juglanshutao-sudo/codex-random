"""Run experiments, replay single paths, or score a local demand history."""

import argparse
import csv
import json
import os
import sys
import tempfile
from pathlib import Path

from experiment import REGIMES, run_experiment, simulate
from forecast import score


def dump_csv(path, rows):
    with path.open('w', newline='', encoding='utf-8') as out:
        writer = csv.DictWriter(out, fieldnames=rows[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def load_series(path):
    values = []
    with path.open(encoding='utf-8-sig', newline='') as source:
        rows = csv.reader(source, strict=True)
        if next(rows, []) != ['demand']:
            raise ValueError('CSV 第一行应为唯一列 demand')
        for row in rows:
            if len(row) != 1 or not row[0].isascii() or not row[0].isdecimal():
                raise ValueError(f'CSV 第 {rows.line_num} 行应为单个非负整数，缺期不可留空')
            values.append(int(row[0]))
    return values


def write_run(args, directory):
    if args.command == 'benchmark':
        seeds, summary, hypotheses = run_experiment()
        dump_csv(directory / 'seeds.csv', seeds)
        dump_csv(directory / 'summary.csv', summary)
        (directory / 'hypotheses.json').write_text(
            json.dumps(hypotheses, indent=2) + '\n', encoding='utf-8')
        print('128 种子 × 5 个情境 × 4 种方法')
        for row in hypotheses:
            print(row)
        return
    if args.command == 'trace':
        series, warmup = simulate(args.regime, args.seed), 700
    else:
        series, warmup = load_series(args.input), args.warmup
    daily_path = directory / 'daily.csv'
    weekly_path = directory / 'weekly.csv'
    with daily_path.open('w', newline='', encoding='utf-8') as day_file, \
            weekly_path.open('w', newline='', encoding='utf-8') as week_file:
        day = csv.DictWriter(day_file, ['day', 'method', 'forecast', 'actual'], lineterminator='\n')
        week = csv.DictWriter(week_file, ['start', 'end', 'method', 'forecast', 'actual',
                                         'cost_1', 'cost_4', 'cost_9'], lineterminator='\n')
        day.writeheader()
        week.writeheader()
        summary = score(series, warmup, daily=day.writerow, weekly=week.writerow)
    dump_csv(directory / 'summary.csv', summary)
    dump_csv(directory / 'input.csv', [{'demand': x} for x in series])
    print(f"{len(series)} 期，{summary[0]['days']} 次日预测，{summary[0]['weeks']} 个完整周 / 方法")
    print('方法          日偏差      日 MAE       周成本 (短缺×4)')
    for row in summary:
        print(f"{row['method']:<10} {row['bias']:8.3f} {row['mae']:10.3f} {row['week_cost_4']:14.3f}")


def main():
    parser = argparse.ArgumentParser(description='间歇需求实验台：可追溯的预测回测')
    sub = parser.add_subparsers(dest='command', required=True)
    bench = sub.add_parser('benchmark', help='复现登记实验')
    trace = sub.add_parser('trace', help='导出单条合成路径和逐原点账本')
    trace.add_argument('regime', choices=REGIMES)
    trace.add_argument('seed', type=int)
    user = sub.add_parser('score', help='对逐期需求 CSV 回测')
    user.add_argument('input', type=Path)
    user.add_argument('--warmup', required=True, type=int)
    for command in (bench, trace, user):
        command.add_argument('--out', type=Path, required=True, help='新的结果目录')
    args = parser.parse_args()
    try:
        if args.out.exists():
            raise ValueError('目标已存在，请选择新目录')
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=args.out.parent) as temporary:
            result = Path(temporary) / 'results'
            result.mkdir()
            write_run(args, result)
            os.rename(result, args.out)
    except (ValueError, OSError, csv.Error) as exc:
        parser.exit(2, f'未能完成：{exc}\n')
    print(f'已保存 {args.out}')


if __name__ == '__main__':
    main()
