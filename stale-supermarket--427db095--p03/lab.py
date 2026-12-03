#!/usr/bin/env python3
"""Route replay and paired experiments for stale queue telemetry."""
import argparse
import csv
import json
import math
from pathlib import Path
from random import Random
from statistics import fmean

from queue_model import SCALE, generate, load_jobs, simulate, ticks, seconds


def csv_out(path, rows, fields=None):
    with path.open('w', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields or list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def audit(jobs, n, rows, completed, busy):
    previous = [0] * n
    counts = [0] * n
    work = [0] * n
    if len(rows) != len(jobs):
        raise RuntimeError('missing dispatch')
    for i, (job, row) in enumerate(zip(jobs, rows)):
        s = row.server
        if (row.id != i or s not in (job.a, job.b) or
                row.start != max(job.arrival, previous[s]) or
                row.wait != row.start - job.arrival or
                row.finish != row.start + job.service):
            raise RuntimeError(f'FIFO/service conservation failed at request {i}')
        counts[s] += 1
        work[s] += job.service
        previous[s] = row.finish
    if counts != completed or work != busy:
        raise RuntimeError('per-server drain/service conservation failed')
    return [dict(server=i, completed=counts[i], service=seconds(work[i]), last_finish=seconds(previous[i]))
            for i in range(n)]


def nearest(values, p):
    return sorted(values)[math.ceil(p * len(values)) - 1]


def metrics(jobs, rows, warm):
    selected = [(j, r) for j, r in zip(jobs, rows) if j.arrival >= warm]
    if not selected:
        raise ValueError('no measured arrivals; increase the horizon or lower the warmup')
    waits = [seconds(r.wait) for _, r in selected]
    q = [r.true_a if r.server == j.a else r.true_b for j, r in selected]
    return dict(measured=len(waits), mean_wait=fmean(waits), p50_wait=nearest(waits, .5),
                p95_wait=nearest(waits, .95), wrong_rate=fmean(r.wrong for _, r in selected),
                chosen_queue=fmean(q), max_wait=max(waits))


def bootstrap(values):
    """Percentile interval for a mean, resampling entire independent runs."""
    if len(set(values)) == 1:
        return values[0], values[0]
    rng = Random(72031)
    size = len(values)
    means = sorted(fmean(rng.choices(values, k=size)) for _ in range(4000))
    return means[99], means[3899]


TRACE_FIELDS = ('id', 'arrival', 'service', 'a', 'b', 'tie', 'snapshot', 'age', 'seen_a',
                'seen_b', 'true_a', 'true_b', 'server', 'wrong', 'wait', 'other_wait', 'start', 'finish')


def sample(args):
    horizon = ticks(args.horizon)
    if not (0 < args.load < 1 and args.batch >= 1 and horizon > 0):
        raise ValueError('require 0 < load < 1, batch >= 1 and horizon > 0')
    jobs = generate(args.servers, args.load, args.batch, horizon, args.seed)
    if not jobs:
        raise ValueError('no generated requests; increase the horizon')
    args.out.parent.mkdir(exist_ok=True, parents=True)
    records = (dict(arrival=seconds(j.arrival), service=seconds(j.service),
                    a=j.a, b=j.b, tie=j.tie) for j in jobs)
    csv_out(args.out, records, ['arrival', 'service', 'a', 'b', 'tie'])
    print(f'Wrote {len(jobs)} requests to {args.out}')


def replay(args):
    period = ticks(args.period)
    if period < 0:
        raise ValueError('period must be nonnegative')
    jobs = load_jobs(args.input, args.servers)
    if not jobs:
        raise ValueError('input contains no requests')
    args.out.mkdir(exist_ok=True, parents=True)
    audits = []
    summary = []
    for policy in ('random', 'fresh', 'stale'):
        rows, completed, busy = simulate(jobs, args.servers, policy, period)
        for entry in audit(jobs, args.servers, rows, completed, busy):
            audits.append(dict(policy=policy, **entry))
        records = []
        for job, row in zip(jobs, rows):
            age = job.arrival - row.snapshot if row.snapshot is not None else None
            records.append(dict(id=row.id, arrival=seconds(job.arrival), service=seconds(job.service),
                                a=job.a, b=job.b, tie=job.tie, snapshot=seconds(row.snapshot),
                                age=seconds(age), seen_a=row.seen_a, seen_b=row.seen_b,
                                true_a=row.true_a, true_b=row.true_b, server=row.server,
                                wrong=int(row.wrong), wait=seconds(row.wait), other_wait=seconds(row.other_wait),
                                start=seconds(row.start),
                                finish=seconds(row.finish)))
        csv_out(args.out / f'{policy}.csv', records, TRACE_FIELDS)
        summary.append(dict(policy=policy, **metrics(jobs, rows, 0)))
    csv_out(args.out / 'servers.csv', audits)
    csv_out(args.out / 'summary.csv', summary)
    for item in summary:
        print(f"{item['policy']:7}  n={item['measured']}  mean_wait={item['mean_wait']:.4f}  "
              f"p95={item['p95_wait']:.4f}  longer_candidate={item['wrong_rate']:.2%}")
    print(f'Wrote request traces and drained server ledger to {args.out}')


PHASE_FIELDS = ('batch', 'seed', 'period', 'quarter', 'measured', 'longer_queue',
                'longer_queue_shorter_wait', 'excess_wait_sum')


def phases(jobs, routes, warm, period):
    counts = [[0, 0, 0, 0] for _ in range(4)]
    for job, route in zip(jobs, routes):
        if job.arrival < warm:
            continue
        age = job.arrival - route.snapshot
        group = counts[4 * age // period]
        group[0] += 1
        group[1] += route.wrong
        group[2] += route.wrong and route.wait < route.other_wait
        group[3] += max(0, route.wait - route.other_wait)
    for quarter, (total, longer, faster, excess) in enumerate(counts, 1):
        yield dict(quarter=quarter, measured=total, longer_queue=longer,
                   longer_queue_shorter_wait=faster, excess_wait_sum=seconds(excess))


def study(args):
    warm, horizon = ticks(args.warmup), ticks(args.horizon)
    periods = [ticks(v) for v in args.periods.split(',')]
    batches = [int(v) for v in args.batches.split(',')]
    if not (0 <= warm < horizon and 0 < args.load < 1 and args.reps >= 2):
        raise ValueError('require 0 <= warmup < horizon, 0 < load < 1 and reps >= 2')
    if min(batches) < 1 or min(periods) < 0:
        raise ValueError('batches must be positive and periods nonnegative')
    if len(set(periods)) != len(periods) or len(set(batches)) != len(batches):
        raise ValueError('periods and batches must be unique')
    rows = []
    summaries = []
    ledgers = []
    phase_rows = []
    for batch in batches:
        by_policy = {}
        for seed in range(args.seed, args.seed + args.reps):
            jobs = generate(args.servers, args.load, batch, horizon, seed)
            policies = [('random', 0), ('fresh', 0)] + [('stale', p) for p in periods]
            for policy, period in policies:
                routes, completed, busy = simulate(jobs, args.servers, policy, period)
                audited = audit(jobs, args.servers, routes, completed, busy)
                key = dict(batch=batch, seed=seed, policy=policy, period=seconds(period) if policy == 'stale' else '')
                for entry in audited:
                    ledgers.append(dict(**key, **entry))
                if policy == 'stale' and period > 0:
                    phase_rows.extend(dict(batch=batch, seed=seed, period=seconds(period), **p)
                                      for p in phases(jobs, routes, warm, period))
                m = metrics(jobs, routes, warm)
                rows.append(dict(**key, arrivals=len(jobs), completed=sum(completed),
                                 service=seconds(sum(busy)), **m))
                by_policy.setdefault((policy, period), []).append(m)
        for period in periods:
            stale = by_policy['stale', period]
            for base in ('random', 'fresh'):
                baseline = by_policy[base, 0]
                paired = [s['mean_wait'] - b['mean_wait'] for s, b in zip(stale, baseline)]
                lo, hi = bootstrap(paired)
                summaries.append(dict(batch=batch, period=seconds(period), baseline=base,
                                      reps=len(paired), mean_stale=fmean(s['mean_wait'] for s in stale),
                                      mean_baseline=fmean(b['mean_wait'] for b in baseline),
                                      mean_difference=fmean(paired), low95=lo, high95=hi,
                                      stale_wrong_rate=fmean(s['wrong_rate'] for s in stale),
                                      mean_run_p95=fmean(s['p95_wait'] for s in stale)))
    args.out.mkdir(exist_ok=True, parents=True)
    csv_out(args.out / 'replicates.csv', rows)
    csv_out(args.out / 'paired.csv', summaries)
    csv_out(args.out / 'phase.csv', phase_rows, PHASE_FIELDS)
    csv_out(args.out / 'servers.csv', ledgers)
    settings = dict(servers=args.servers, load=args.load, batches=batches, periods=list(map(seconds, periods)),
                    warmup=seconds(warm), horizon=seconds(horizon), first_seed=args.seed, reps=args.reps,
                    bootstrap_seed=72031, resamples=4000, time_ticks_per_unit=SCALE)
    (args.out / 'settings.json').write_text(json.dumps(settings, indent=2, default=str) + '\n', encoding='utf-8')
    print('batch  period  baseline   stale−baseline    paired 95% interval  wrong')
    for x in summaries:
        print(f"{x['batch']:5d}  {x['period']:6g}  {x['baseline']:8}  {x['mean_difference']:14.3f}"
              f"    [{x['low95']:7.3f}, {x['high95']:7.3f}]  {x['stale_wrong_rate']:5.1%}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmds = parser.add_subparsers(required=True)
    sample_cmd = cmds.add_parser('sample', help='export one repeatable arrival stream to CSV')
    sample_cmd.add_argument('--servers', type=int, default=12)
    sample_cmd.add_argument('--load', type=float, default=.8)
    sample_cmd.add_argument('--batch', type=int, default=8)
    sample_cmd.add_argument('--seed', type=int, default=6300)
    sample_cmd.add_argument('--horizon', default='8')
    sample_cmd.add_argument('--out', type=Path, required=True)
    sample_cmd.set_defaults(func=sample)
    replay_cmd = cmds.add_parser('replay', help='replay one input CSV across three policies')
    replay_cmd.add_argument('input', type=Path)
    replay_cmd.add_argument('--servers', type=int, default=2)
    replay_cmd.add_argument('--period', default='1')
    replay_cmd.add_argument('--out', type=Path, required=True)
    replay_cmd.set_defaults(func=replay)
    study_cmd = cmds.add_parser('study', help='paired experiment with independent replicated arrival streams')
    study_cmd.add_argument('--servers', type=int, default=12)
    study_cmd.add_argument('--load', type=float, default=.8)
    study_cmd.add_argument('--batches', default='1,8')
    study_cmd.add_argument('--periods', default='0,0.5,2,8,32')
    study_cmd.add_argument('--horizon', default='400')
    study_cmd.add_argument('--warmup', default='100')
    study_cmd.add_argument('--reps', type=int, default=16)
    study_cmd.add_argument('--seed', type=int, default=6300)
    study_cmd.add_argument('--out', type=Path, required=True)
    study_cmd.set_defaults(func=study)
    args = parser.parse_args()
    try:
        if args.servers < 2:
            raise ValueError('need at least two servers')
        args.func(args)
    except (OSError, ValueError) as exc:
        parser.exit(2, f'error: {exc}\n')


if __name__ == '__main__':
    main()
