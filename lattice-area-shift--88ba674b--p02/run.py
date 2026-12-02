"""Run a new simulation or reopen the saved integer hit counts."""
import argparse
import csv
import gzip
import io
import json
import os
from dataclasses import asdict
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from area import Case, METHODS, sample, study_cases, summarize


def write_run(out, cases, repeats, seed):
    if out.exists():
        raise ValueError(f'output already exists: {out}')
    if repeats < 2 or seed < 0:
        raise ValueError('at least 2 repeats and a nonnegative seed required')
    out.parent.mkdir(parents=True, exist_ok=True)
    manifest = dict(format=1, seed=seed, repeats=repeats, numpy=np.__version__,
                    generator='PCG64', cases=[asdict(c) for c in cases])
    with TemporaryDirectory(dir=out.parent) as tmp:
        stage = Path(tmp)/'run'
        stage.mkdir()
        (stage/'manifest.json').write_text(json.dumps(manifest, indent=2)+'\n')
        all_rows = []
        with (stage/'hits.csv.gz').open('wb') as file, gzip.GzipFile(
                filename='', fileobj=file, mode='wb', mtime=0) as gz, io.TextIOWrapper(
                gz, encoding='ascii', newline='') as stream:
            writer = csv.writer(stream, lineterminator='\n')
            writer.writerow(['case', 'trial', *METHODS])
            for idx, case in enumerate(cases):
                samples = {method: sample(case, method, repeats, seed) for method in METHODS}
                writer.writerows((idx, i, *v) for i, v in enumerate(zip(*samples.values())))
                all_rows.extend(dict(case=idx, **row) for row in summarize(case, samples))
        write_summary(stage/'summary.csv', all_rows)
        os.rename(stage, out)
    return all_rows


def write_summary(path, rows):
    with path.open('w', newline='') as f:
        writer = csv.DictWriter(f, rows[0].keys(), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def load_run(folder):
    manifest = json.loads((folder/'manifest.json').read_text())
    if manifest.get('format') != 1:
        raise ValueError('unknown run format')
    cases = [Case(**c) for c in manifest['cases']]
    repeats = manifest['repeats']
    if not cases or type(repeats) is not int or repeats < 2:
        raise ValueError('invalid run manifest')
    counts = [[] for _ in cases]
    with gzip.open(folder/'hits.csv.gz', 'rt') as f:
        reader = csv.reader(f)
        if next(reader, []) != ['case', 'trial', *METHODS]:
            raise ValueError('unexpected hits header')
        for row_no, row in enumerate(reader):
            case_id, trial, *hits = map(int, row)
            if (case_id, trial) != divmod(row_no, repeats) or not 0 <= case_id < len(cases):
                raise ValueError('invalid case or trial order')
            if len(hits) != len(METHODS) or any(h < 0 or h > cases[case_id].m**2 for h in hits):
                raise ValueError('invalid hit count')
            counts[case_id].append(hits)
    if any(len(group) != repeats for group in counts):
        raise ValueError('missing trials')
    return [(c, dict(zip(METHODS, np.array(group, dtype=int).T))) for c, group in zip(cases, counts)]


def display(cases, rows):
    print(' m  shape   angle  method        RMSE      var/IID    95% interval       zero/repeats')
    for row in rows:
        case = cases[row['case']]
        ratio = 'n/a' if row['ratio'] is None else f"{row['ratio']:.3f}"
        interval = 'n/a' if row['lower95'] is None else f"[{row['lower95']:.3f}, {row['upper95']:.3f}]"
        print(f"{case.m:2d}  {case.shape:5}  {case.angle:5g}  {row['method']:10}  {row['rmse']:.6f}  "
              f"{ratio:>7}    {interval:<18} {row['zero_count']}/{row['repeats']}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    study = commands.add_parser('study', help='run the predeclared six cases')
    measure = commands.add_parser('measure', help='run one custom shape')
    for p in (study, measure):
        p.add_argument('--out', type=Path, required=True, help='new output directory')
        p.add_argument('--repeats', type=int, default=4096)
        p.add_argument('--seed', type=int, default=20261202)
    measure.add_argument('--grid', type=int, required=True)
    shape = measure.add_mutually_exclusive_group(required=True)
    shape.add_argument('--rect', nargs=2, type=float, metavar=('WIDTH', 'HEIGHT'))
    shape.add_argument('--radius', type=float)
    measure.add_argument('--angle', type=float, default=0.)
    report = commands.add_parser('report', help='recompute summaries from archived hits')
    report.add_argument('folder', type=Path)
    args = parser.parse_args()
    try:
        if args.command == 'report':
            saved = load_run(args.folder)
            cases = [case for case, _ in saved]
            rows = [dict(case=i, **row) for i, (case, samples) in enumerate(saved)
                    for row in summarize(case, samples)]
        else:
            cases = study_cases()
            if args.command == 'measure':
                cases = ([Case(args.grid, 'rect', *args.rect, args.angle)] if args.rect else
                         [Case(args.grid, 'disk', 2*args.radius, 2*args.radius, args.angle)])
            rows = write_run(args.out, cases, args.repeats, args.seed)
        display(cases, rows)
    except (OSError, EOFError, ValueError, TypeError, KeyError) as exc:
        parser.exit(2, f'error: {exc}\n')


if __name__ == '__main__':
    main()
