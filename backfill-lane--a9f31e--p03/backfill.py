"""EASY/FIFO discrete event replay for rigid jobs on interchangeable slots."""
import argparse
import csv
import json
import math
import random
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path
from statistics import mean


@dataclass(frozen=True)
class Job:
    id: str
    arrival: int
    width: int
    duration: int
    limit: int


@dataclass(frozen=True)
class Run:
    job: Job
    start: int
    slots: tuple[int, ...]
    reason: str

    @property
    def end(self):
        return self.start + self.job.duration

    @property
    def wait(self):
        return self.start - self.job.arrival


def check(jobs, capacity):
    if capacity < 1 or not jobs:
        raise ValueError('capacity must be positive and trace nonempty')
    if len({j.id for j in jobs}) != len(jobs):
        raise ValueError('duplicate job ID')
    for j in jobs:
        if not j.id.strip() or not (0 <= j.arrival and 1 <= j.width <= capacity and 1 <= j.duration <= j.limit):
            raise ValueError(f'invalid job {j.id!r}: require arrival >= 0, fitting width, and 1 <= duration <= limit')


def reservation(active, free_count, width):
    releases = Counter()
    for run in active:
        releases[run.start + run.job.limit] += run.job.width
    for time, released in sorted(releases.items()):
        free_count += released
        if free_count >= width:
            return time, free_count - width
    raise AssertionError('a valid job must eventually fit')


def simulate(jobs, capacity, policy):
    check(jobs, capacity)
    if policy not in ('fifo', 'easy'):
        raise ValueError('unknown policy')
    incoming = sorted(jobs, key=lambda j: j.arrival)  # Python stable sort retains CSV order.
    cursor = 0
    waiting, active, runs, promises = [], [], [], []
    now = incoming[0].arrival
    while cursor < len(incoming) or waiting:
        active = [run for run in active if run.end > now]
        while cursor < len(incoming) and incoming[cursor].arrival <= now:
            waiting.append(incoming[cursor])
            cursor += 1
        occupied = {slot for run in active for slot in run.slots}
        free = [slot for slot in range(capacity) if slot not in occupied]

        def launch(job, reason):
            run = Run(job, now, tuple(free[:job.width]), reason)
            del free[:job.width]
            active.append(run)
            runs.append(run)

        while waiting and waiting[0].width <= len(free):
            launch(waiting.pop(0), 'head')
        if waiting and policy == 'easy':
            head = waiting[0]
            shadow, surplus = reservation(active, len(free), head.width)
            promises.append({'event': now, 'head': head.id, 'promised_start': shadow,
                             'extra_slots': surplus})
            kept = [head]
            for job in waiting[1:]:
                crosses = now + job.limit > shadow
                if job.width <= len(free) and (not crosses or job.width <= surplus):
                    launch(job, 'extra_slots' if crosses else 'before_shadow')
                    if crosses:
                        surplus -= job.width
                else:
                    kept.append(job)
            waiting = kept
        if cursor < len(incoming) or waiting:
            events = [run.end for run in active]
            if cursor < len(incoming):
                events.append(incoming[cursor].arrival)
            now = min(events)
    return runs, promises


def nearest95(values):
    return sorted(values)[(95 * len(values) + 99) // 100 - 1] if values else None


def metrics(runs, promises, capacity):
    horizon = max(r.end for r in runs) - min(r.job.arrival for r in runs)
    starts = {r.job.id: r.start for r in runs}
    waits = [r.wait for r in runs]
    result = {'horizon': horizon, 'util': sum(r.job.width * r.job.duration for r in runs) / (capacity * horizon),
              'mean_wait': mean(waits), 'p95_wait': nearest95(waits), 'backfills': sum(r.reason != 'head' for r in runs),
              'promises': len(promises), 'violations': sum(starts[p['head']] > p['promised_start'] for p in promises)}
    for name, wide in [('narrow', False), ('wide', True)]:
        group = [r for r in runs if (2 * r.job.width > capacity) == wide]
        result[name + '_n'] = len(group)
        result[name + '_p95'] = nearest95([r.wait for r in group])
        result[name + '_util'] = sum(r.job.width * r.job.duration for r in group) / (capacity * horizon)
    return result


def generate(seed, n, load, wide_share, factor):
    if n < 1 or not (0 < load <= 1 and 0 <= wide_share <= 1) or factor < 1:
        raise ValueError('require n >= 1, 0 < load <= 1, 0 <= wide-share <= 1, limit-factor >= 1')
    rng = random.Random(seed)
    mean_width = (1 - wide_share) * 1.5 + wide_share * 6.5
    gap = mean_width * 7.5 / (8 * load)
    clock = 0.0
    jobs = []
    for i in range(n):
        if i:
            clock += rng.expovariate(1 / gap)
        choices = (5, 8) if rng.random() < wide_share else (1, 2)
        w = rng.choice(choices)
        d = rng.randint(3, 12)
        jobs.append(Job(f'J{i:04d}', int(clock), w, d, d * factor))
    return jobs


def write_csv(path, rows, fields=None):
    with path.open('w', newline='', encoding='utf-8') as stream:
        w = csv.DictWriter(stream, fieldnames=fields or list(rows[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def read_jobs(path):
    with path.open(newline='', encoding='utf-8-sig') as stream:
        reader = csv.DictReader(stream)
        if not {'id', 'arrival', 'width', 'duration', 'limit'} <= set(reader.fieldnames or []):
            raise ValueError('trace needs id,arrival,width,duration,limit')
        jobs = []
        for i, row in enumerate(reader, 2):
            try:
                jobs.append(Job(row['id'].strip(), *(int(row[k]) for k in ('arrival', 'width', 'duration', 'limit'))))
            except (ValueError, TypeError, AttributeError) as exc:
                raise ValueError(f'invalid trace row {i}') from exc
    return jobs


def replay(jobs, capacity, out):
    check(jobs, capacity)
    out.mkdir(parents=True, exist_ok=True)
    totals = {}
    for policy in ('fifo', 'easy'):
        runs, promises = simulate(jobs, capacity, policy)
        rows = [dict(**asdict(r.job), start=r.start, end=r.end, wait=r.wait,
                     slots=' '.join(map(str, r.slots)), reason=r.reason) for r in runs]
        write_csv(out / (policy + '.csv'), rows)
        if policy == 'easy':
            write_csv(out / 'reservations.csv', promises, ['event', 'head', 'promised_start', 'extra_slots'])
        totals[policy] = metrics(runs, promises, capacity)
    (out / 'metrics.json').write_text(json.dumps(totals, indent=2) + '\n', encoding='utf-8')
    return totals


def experiment(out, seeds, n, first):
    if seeds < 1:
        raise ValueError('seeds must be positive')
    out.mkdir(parents=True, exist_ok=True)
    data = []
    for load in (0.65, 0.95):
        for wide in (0.25, 0.60):
            for factor in (1, 2):
                for seed in range(first, first + seeds):
                    jobs = generate(seed, n, load, wide, factor)
                    fifo, _ = simulate(jobs, 8, 'fifo')
                    easy, promises = simulate(jobs, 8, 'easy')
                    row = dict(load=load, wide_share=wide, limit_factor=factor, seed=seed, jobs=n)
                    for key, result in [('fifo', metrics(fifo, [], 8)), ('easy', metrics(easy, promises, 8))]:
                        row.update({key + '_' + k: v for k, v in result.items()})
                    baseline = {r.job.id: r for r in fifo}
                    for name, is_wide in [('narrow', False), ('wide', True)]:
                        group = [r for r in easy if (r.job.width > 4) == is_wide]
                        row[name + '_later_fraction'] = mean(r.wait > baseline[r.job.id].wait for r in group) if group else None
                    data.append(row)
    write_csv(out / 'runs.csv', data)
    return len(data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest='command', required=True)
    sim = subs.add_parser('replay', help='replay one CSV under both policies')
    sim.add_argument('trace', type=Path)
    sim.add_argument('--capacity', type=int, required=True)
    sim.add_argument('--out', type=Path, required=True)
    gen = subs.add_parser('generate', help='save an eight-slot synthetic workload')
    for flag, kind, default in [('seed', int, 1700), ('jobs', int, 240), ('load', float, .95),
                                ('wide-share', float, .25), ('limit-factor', int, 1)]:
        gen.add_argument('--' + flag, type=kind, default=default)
    gen.add_argument('--out', type=Path, required=True)
    exp = subs.add_parser('experiment', help='run all eight paired workload conditions')
    exp.add_argument('--seeds', type=int, default=24)
    exp.add_argument('--first-seed', type=int, default=1700)
    exp.add_argument('--jobs', type=int, default=240)
    exp.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == 'generate':
            jobs = generate(args.seed, args.jobs, args.load, args.wide_share, args.limit_factor)
            args.out.parent.mkdir(parents=True, exist_ok=True)
            write_csv(args.out, [asdict(j) for j in jobs])
        elif args.command == 'experiment':
            count = experiment(args.out, args.seeds, args.jobs, args.first_seed)
            print(f'{count} paired runs in {args.out / "runs.csv"}')
        else:
            print(json.dumps(replay(read_jobs(args.trace), args.capacity, args.out), indent=2))
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()
