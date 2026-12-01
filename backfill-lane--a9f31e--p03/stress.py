"""Post-registration diagnostics for common horizons and following rigid jobs."""
import argparse
from pathlib import Path
from statistics import mean

from backfill import Job, generate, metrics, read_jobs, simulate, write_csv


HERE = Path(__file__).resolve().parent


def prefix_work(runs, cutoff):
    """Busy slot-ticks accumulated strictly before cutoff, from time zero."""
    return sum(r.job.width * max(0, min(r.end, cutoff) - r.start) for r in runs)


def common_horizon():
    rows = []
    for load in (.65, .95):
        for wide in (.25, .60):
            for factor in (1, 2):
                for seed in range(1700, 1724):
                    jobs = generate(seed, 240, load, wide, factor)
                    cutoff = jobs[-1].arrival
                    submitted = sum(j.width * j.duration for j in jobs)
                    row = dict(load=load, wide_share=wide, limit_factor=factor,
                               seed=seed, last_arrival=cutoff, submitted_slot_ticks=submitted)
                    for policy in ('fifo', 'easy'):
                        runs, _ = simulate(jobs, 8, policy)
                        busy = prefix_work(runs, cutoff)
                        row[policy + '_busy_slot_ticks'] = busy
                        row[policy + '_prefix_util'] = busy / (8 * cutoff)
                        row[policy + '_remaining_slot_ticks'] = submitted - busy
                    rows.append(row)
    return rows


def follower_grid():
    base = read_jobs(HERE / 'examples' / 'reservation.csv')
    rows = []
    for width in range(1, 5):
        for duration in range(1, 41):
            jobs = [*base, Job('D', 1, width, duration, duration)]
            row = dict(width=width, duration=duration)
            for policy in ('fifo', 'easy'):
                runs, promises = simulate(jobs, 4, policy)
                score = metrics(runs, promises, 4)
                row.update({policy + '_' + key: score[key] for key in ('horizon', 'util', 'mean_wait', 'violations')})
                row.update({policy + '_start_' + r.job.id: r.start for r in runs})
            row['delta_horizon'] = row['easy_horizon'] - row['fifo_horizon']
            rows.append(row)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True, type=Path, help='output directory')
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    windows = common_horizon()
    write_csv(args.out / 'common-horizon.csv', windows)
    for row in windows[::24]:
        group = [r for r in windows if all(row[k] == r[k] for k in ('load', 'wide_share', 'limit_factor'))]
        print(row['load'], row['wide_share'], row['limit_factor'],
              'mean prefix utilization difference (pp)',
              round(100 * mean(r['easy_prefix_util'] - r['fifo_prefix_util'] for r in group), 4))
    grid = follower_grid()
    write_csv(args.out / 'follower-grid.csv', grid)
    deltas = [r['delta_horizon'] for r in grid]
    print('EASY shorter / equal / longer:', sum(d < 0 for d in deltas),
          deltas.count(0), sum(d > 0 for d in deltas))


if __name__ == '__main__':
    main()
